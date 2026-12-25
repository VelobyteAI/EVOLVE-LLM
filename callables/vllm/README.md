# vLLM

**[model.py](model.py) has been verified on vLLM 0.34.0 (`Qwen/Qwen3-0.6B`, `bfloat16`, RTX 3080 Ti, `gpu_memory_utilization: 0.28`, ~3.26 GiB VRAM).** It uses internal interfaces, which change between versions. Run the [checker](../check/README.md) on your node before you serve with it. On `Qwen3-0.6B` `bfloat16` (`5` sequences of `64` tokens, `--allow 50`), all 13 checks passed on both default `FLASH_ATTN` (`forks` 0/400, `draws` 0/208, `wants` 0/106, `answered` 0/520, `form` 0/1824, `close` 0/2) and `TRITON_ATTN` with `cudagraph_mode: "FULL"` (`draws` 0/208, `answered` 0/520, `form` 0/1824, `close` 0/2; `bfloat16` rounding diffs `1–15` across `chunks`/`rollback`/`reuse`/`idle`/`forks`/`wants`/`modes`/`batches`).

```json
{"command": ["python3", "callables/process/serve.py", "callables/vllm/model.py"], "model": "deepseek-ai/DeepSeek-V3", "dtype": "auto", "budget": 8192, "engine": {"tensor_parallel_size": 8}}
```

`engine` holds any other field of vLLM's `EngineArgs`. `budget` is the most tokens in one forward pass.

For workers that mix undrafted, fixed-draft, and variable-draft batches (such as n-gram drafting where each row guesses `0..K` tokens), `TRITON_ATTN` supports `CUDAGraphMode.FULL` for arbitrary batch shapes (`AttentionCGSupport.ALWAYS`), giving `FULL` CUDA graphs for `q = 1`, `q = 1 + K`, mixed query lengths, and small prefills without needing a fixed `speculative_config`:

```json
"engine": {
  "attention_backend": "TRITON_ATTN",
  "compilation_config": {"cudagraph_mode": "FULL", "max_prefill_cudagraph_capture_tokens": 128}
}
```

If using `FLASH_ATTN` on GPUs where it only supports uniform-batch full graphs (such as SM86), pass `speculative_config` for a fixed draft count `K` (for example `K = 4`) and a prefill/mixed graph ceiling so uniform `1 + K`-token verification batches hit `FULL` CUDA graphs (leave `speculative_config` unset for undrafted workers so `1`-token decode keeps `FULL` CUDA graphs):

```json
"engine": {
  "compilation_config": {"max_prefill_cudagraph_capture_tokens": 128},
  "speculative_config": {"method": "ngram", "num_speculative_tokens": 4, "prompt_lookup_min": 1, "prompt_lookup_max": 1}
}
```

## Sizes to capture

With `cudagraph_mode: "FULL"`, a step runs in the smallest captured graph that holds its tokens, and it costs what that graph costs. Larger is not always dearer: a card can take longer for some sizes than for the next larger ones. If such a size is left out, its steps use the larger graph and get cheaper. `prefill_cudagraph_capture_token_sizes` in `engine.compilation_config` lists exactly the sizes to capture and replaces the grid up to `max_prefill_cudagraph_capture_tokens`.

The list is worth measuring for your own card, model and `dtype`:

1. Capture many sizes, closely spaced. On an otherwise idle card, fill all sequences with texts of a usual length, and repeat a call of `forward` in which every row feeds one token and one row feeds as many more as reach the size. Take the median time until the choices are read, for each size.
2. Leave out each size that takes longer than a larger one, and keep the sizes at which the time rises.
3. Measure again with the new list and with vLLM's own. Look at the steps that should get cheaper, and also at the steps with one token per row, with fewer sequences, with prompts alone and with prompts that join. None of them should get dearer.

The table also tells a drafter how many guesses cost nothing: those that fit under the next rise. Compare no replies between two lists, since another size changes the arithmetic slightly.

## Copies between sequences

Set `VLLM_KV_CACHE_LAYOUT=BLNHC` in the environment of the server, or in the command, if your attention backend takes it:

```json
"command": ["env", "VLLM_KV_CACHE_LAYOUT=BLNHC", "python3", "callables/process/serve.py", "callables/vllm/model.py"]
```

vLLM usually keeps the cache of each layer in one piece and copies blocks layer by layer. The host launches every step of that, so a call that copies a few tokens can take longer than one that computes them. With this layout the blocks of all layers lie together, and vLLM copies them in one step. It reads all sources before it writes, so a sequence can be source and target in the same call. The other steps took no longer with `TRITON_ATTN`. No other backend was tried. vLLM refuses to start with a layout that a backend does not support.

## How it runs

It builds vLLM's `EngineCore`, which loads the model, sizes the cache and compiles, and then never uses its scheduler. Without `share`, each sequence owns a fixed set of cache blocks, so a kept history stays resident without vLLM's prefix cache, and a fork uses vLLM's own block copies. Sequences that go on or roll back stay in vLLM's worker state and update incrementally via `CachedRequestData`: their new tokens are written straight into the pinned memory that vLLM's kernels read, and their lengths with one staged write; fresh starts and fork targets recreate their `NewRequestData`.

A row may be written directly only if every call that reads that place has been answered. That holds for tokens that go on from an answered text. A new text goes through vLLM's own staged writes, because a call that is still out may read the row it replaces.

The total length of a text is not written to vLLM's `total_len`, since nothing in this callable reads it there. A logits processor of your own, given in `engine`, would see an old value, so do not use one that depends on it.

A function sent to the workers runs the forward pass and takes the hidden states before vLLM samples. When every scheduled token in the batch needs a logit (true for decode and drafted verification batches), it slices `state.hidden_states[: total_num_scheduled_tokens]` directly without building index tensors or copying hidden states; otherwise it reuses GPU `batch.logits_indices` when `scheduled_spec_decode_tokens` covers each row's extra answers or selects the wanted positions from the same hidden states. Non-finite checks and argmax indices are transferred in a single fused device-to-host pass.

`forward` returns once the pass is launched, so [two calls overlap](../process/README.md#work-in-flight). The choices are written to vLLM's `last_sampled_tokens` on the device, and a row with the tokens `[-1]` has its length set above `prefill_len`, so that vLLM takes its input from there. A choice that is not finite reaches the host as -1 and fails its entry. A call first empties the place where its answers will be kept, so a call that fails halfway never hands out those of an earlier one. vLLM's host buffers for staged writes have two slots, so each call applies its writes once. If vLLM raises in the middle of a pass, writes that were staged and not applied are dropped before the next one, and every sequence is given to vLLM anew. The call is then [asked again in parts](../process/README.md#failure).

[test](test) needs a card. Its own limits fit Qwen3-0.6B. Give it no fewer sequences and no shorter ones: with fewer it can miss a fault. Use `float32` with `TRITON_F32_DEFAULT=ieee`, since Triton otherwise multiplies less exactly. It keeps the device behind the host and requires equal answers, and wrong ones from a copy of `model.py` that applies twice. In many of its calls one sequence is source and target of copies, so one that carries out copies in turn must give wrong answers too. It also makes calls of several rows raise, before and after their writes were staged, and requires that every entry is still answered as if nothing had happened. After an error whole texts are fed again, which changes the arithmetic of shorter formats, so this part fails with `bfloat16`. A copy that does not drop the staged writes must give wrong answers. Run it after every change of vLLM's version.

Two calls in flight are not tested with tensor parallelism.

| Mode | vLLM's choice |
| --- | --- |
| 0 | Its own dispatch: a captured whole graph or captured pieces where one fits the shape, and launches from the host otherwise |
| 1 | Launches from the host for every step, with no captured graph |

`cudagraph_mode` in `engine.compilation_config` decides what is captured. If it is `NONE`, only one mode is offered.

Before it reports that it is ready, it makes two calls that no captured graph covers: one sequence with as many tokens as it may feed at once, then two sequences together. vLLM compiles an attention kernel at the first call of each kind, with one row or with several, and keeps it on disk for that configuration. That is a noticeable pause, once for each configuration, and would otherwise fall on a client.

It refuses to open with a model that has more than one kind of cache or a window, with pipeline or data parallelism, with the older model runner, or with too few blocks for all sequences at full length. Lower the limits, or raise `gpu_memory_utilization` in `engine`.

Without [`share`](#shared-memory) it then says on stderr how many texts of full length the cache holds, and what the capacity is. If the first number is much higher, there is room for more replies at once. Don't set the capacity to that number itself: more sequences also take some memory outside the cache.

## Settings

It takes `temperature`, `top_p`, `top_k`, `min_p` and `seed`, and vLLM's own sampler draws the token. vLLM makes its noise from the seed, the position in the text and the token, so the same text under the same settings gives the same token as far as the arithmetic is the same. Without a temperature, or with 0, the reply is the most likely token, chosen as without settings. A value beyond vLLM's limits is moved to the nearest one, and one that is no number counts as not given. With Qwen3-0.6B, a call in which one or all of sixteen sequences have a temperature took no longer than we could tell from one without.

vLLM compiles the kernels of its sampler at the first start on a machine, with or without settings, and keeps them in the user's cache. That start takes longer and loads every core.

## Shared memory

| In the configuration | Meaning |
| --- | --- |
| `share` | `true` if the sequences share the cache. Otherwise each has a fixed range for a text of full length. |
| `rows` | The most sequences in one pass, by default all. vLLM's `max_num_seqs`. |

With `share`, a sequence takes only the blocks that its text needs, so many more sequences can be open than would fit at full length. That needs an engine that keeps the sum of its texts below the memory. Other engines start only if all sequences fit at full length. The callable tells its number of blocks, less the one that vLLM keeps for itself, and the size of a block.

Sequences with a common beginning share its full blocks, and a last block that is only partly filled is copied before one of them writes to it. vLLM holds state of full length for each row, so set `rows` if there are many sequences. A call with more rows takes several passes. A sequence that has not been used for long loses its row and keeps its blocks.

## Schemas

| In the configuration | Meaning |
| --- | --- |
| `schemas` | `true` if replies can be held to a `response_format` |
| `thinking_ends` | The token that ends the model's thinking. The schema starts behind it. Needed if the model's template leaves the thinking open, and the callable refuses to open without it. |
| `schema_seconds` | How long a schema may take to compile before its requests fail, 60 by default |

vLLM turns the value into a grammar, checks it, and compiles it with xgrammar beside the running calls. A schema that xgrammar cannot use fails, and the reason is in the log. A compile that has begun cannot be stopped, and only `schema_threads` of them run at once, 4 by default. As many schemas that never finish keep every new one waiting until it fails, and a client could send such schemas on purpose. So think twice before you offer this to strangers. An entry has room for 32,000 words of settings, and a schema takes one word a byte.

The mask is applied before the choice. If the last token of a row is still to come, the pass runs at once and the choice of the whole call waits for the call before it. [schemas_test.py](schemas_test.py) tests the grammars without a card, given the path of a tokenizer. [shaped.py](shaped.py) needs a card and a configuration.

## A trained guesser

A draft head is a small network trained to guess the next tokens of one model. Name it as in vLLM:

```json
"engine": {"speculative_config": {"method": "eagle3", "model": "RedHatAI/Qwen3-8B-speculator.eagle3", "num_speculative_tokens": 3}}
```

vLLM's own code runs it after each pass, from the last right token on. The guesses go out [in the report](../../framework/vendor/CALLABLE.md#settings-stores-and-reports), and an engine that reads them, such as [learned](../../framework/first/selections/learned), sends them back to be checked. The model's answers don't depend on them. In `bfloat16` a reply can still part from one without guesses, because several tokens in one pass are rounded otherwise than one at a time, whoever guessed them.

* **It refuses to open** with any kind of head but `eagle3`, with a head of another hidden size or vocabulary, with one whose file lacks a layer, and with one made for another model, if both names are published ones. Otherwise it prints both names. The engine can't notice a missing head: every reply stays right and only takes longer.
* If the head fails during a call, that costs guesses and no answer. The error is on stderr, and the texts of that call have no guesses until they are computed anew.
* Copies between sequences and [texts in host memory](#texts-in-host-memory) include what the head computed. It does not work with [`share`](#shared-memory) yet.

[drafted.py](drafted.py) tests this on a card and says how many tokens a step brings.

## Texts in host memory

| In the configuration | Meaning |
| --- | --- |
| `places` | How many texts may be kept in host memory at once, 0 by default |
| `store_bytes` | How much host memory they share, over all cards. Required with `places`. |

`places` is only a number of names. Each text takes as many blocks as its tokens need: Qwen3-0.6B in `bfloat16` needs 114,688 bytes a token, so 1,000 tokens take about 115 MB. The memory is taken and pinned when the callable opens. A copy that does not fit is not made, and no other text gives way to it, since the engine decides what is kept. At its end the callable prints how often that happened. If it did, raise `store_bytes` or lower `places`.

vLLM's own code (`simple_kv_offload`) lays out the memory and copies the blocks. The copies run on a stream of their own, in the order in which they were asked for. The host does not wait for them. The card does in two cases: a call waits for the texts it takes from the store, and a call that overwrites a sequence waits until that sequence has been copied. A call with notes for the store still waits for the call before it and is finished before the next, so it never overlaps another.

A store pays only if copying a text takes less time than computing it again. Measure that with your model, card and lengths.
## Launching the next pass early

`early_room` in the configuration is 0 by default. With a number, here 4, `model.py` launches the next pass while one with guesses still runs, before the engine has sent anything. The card waits in front of it, by the driver's own `cuStreamWaitValue32`, until the host has written the tokens. Building the inputs then no longer lies between two passes.

* The prepared pass has the same rows and room for one token and `early_room` guesses in each. It fits a message with these rows or fewer, no more guesses, and nothing else new. Set the engine's guesser to no more than that.
* If the message brings something else, the prepared pass runs with nothing in it and is thrown away. That costs one pass.
* A process of its own watches the clock and lets the card go after a second, whatever the host does. A pass that was let go like that is not used. It has a session of its own, so it outlives a host that is killed, and lets the card go then as well. If the clock itself dies, no pass is launched early any more, and a line on standard error says so.
* A prepared pass leaves nothing behind unless it is used: the choice that a later row may start from is written only then. What it writes behind the end of a text is computed again before anybody reads it.
* Tokens are written straight into memory that the card reads. That is allowed for a place only if every call that reads it has been answered, or if nobody uses what such a call computes there. A prepared pass that is thrown away is of the second kind.
* Only passes that a captured graph covers are prepared. If launching one early holds up the host three times, it is not done again.
* The driver loads every card program at the start (`CUDA_MODULE_LOADING=EAGER`). Otherwise the first use of one while the card waits would hold up the host until the clock lets go: the driver loads a program only when it is first used, and waits for the card to stand still. Remember that when you add a step to `launch`: whatever makes the host wait for the card, a value read back for example, stops everything there.
* It needs `cudagraph_mode` `FULL` with captured sizes, and works with one card, and not together with `speculative_config`, `share`, `places` or `schemas`: the callable then refuses to open.

At its end the callable prints how many prepared passes were used, how many were not, and how many the clock let go. [early_test.py](early_test.py) needs a card and a configuration, at `float32` as [test](test) does.

## What to expect

Resident sequences update only their new tokens rather than resending the whole history on every step, and drafted verification batches hit captured graphs (piecewise by default, or `FULL` when `drafts` matches the worker's guess count). Batches change the arithmetic, as they do in vLLM itself.

To compare replies, `"dtype": "float32"` is not enough with `TRITON_ATTN`. Triton multiplies `float32` matrices in the shorter TF32 format where the device has it, so the same text can still part between two runs where two tokens are almost level. Set `TRITON_F32_DEFAULT=ieee` in the environment of the server as well.

## SGLang

There is no SGLang callable. To write one, provide `open` and `forward` as [process](../process/README.md) describes. Inside, build SGLang's model runner without its scheduler and give each sequence a fixed range of token slots in its memory pool. For every call, build a forward batch whose tokens, positions and slots cover the new tokens of each row, run it, and take the logits at all positions rather than the last. For `moves`, copy the slots. The radix cache is not needed, since the worker decides what stays resident. None of this has been checked against SGLang's source.
