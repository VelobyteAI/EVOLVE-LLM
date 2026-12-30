# vLLM

There are two ways to run a model with vLLM's kernels. Both use its loader, its model code and its attention, and never its scheduler.

| File | Take it for |
| --- | --- |
| [forward.py](forward.py) | The kernels and nothing else: a call runs one forward pass and returns the most likely tokens. Calls may overlap, and guesses are checked. Use it to compare or search engines, and as the start of a connection of your own. It takes no settings, so a request with a temperature above 0 is refused. |
| [model.py](model.py) | A server for clients: temperatures, adapters, replies held to a schema, a trained drafter, stored texts and shared memory. The rest of this page is about it. |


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

Set `VLLM_KV_CACHE_LAYOUT=BLNHC` in the command if your attention backend takes it:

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

**A client that sends no `temperature` gets another kind of reply here than from vLLM's own server.** Here it is the most likely token. vLLM takes the model's own settings from its `generation_config.json`, for Qwen3-0.6B a temperature of 0.6, `top_p` 0.95 and `top_k` 20, and 1 if the file names no temperature.

| In the configuration | Meaning |
| --- | --- |
| `defaults` | `"model"` to do as vLLM does. Without it nothing changes. |

With `"defaults": "model"`, each of `temperature`, `top_p`, `top_k` and `min_p` that a client leaves out comes from the model's file, one by one, so a client that sends only a temperature still gets the file's `top_p` and `top_k`. A temperature of 0 always gives the most likely token.

* Like vLLM, it doesn't look at `do_sample`. It takes `generation_config` and `override_generation_config` in `engine` into account.
* At the start it says on stderr which settings count, and names what the file asks for beyond the menu, such as a `repetition_penalty`. That is not applied.
* Replies then vary from request to request, unless the client sends a `seed` or a temperature of 0. Guesses are right less often when tokens are drawn, so replies can take longer.
* A worker with `"menu": false` is refused, since nobody could then ask for the most likely token.
* **Not with an engine for `welcoming`, such as `smooth`:** it passes no settings on, so every reply would be drawn, also for a client that sends 0.
* With several cards, set `defaults` the same for all: the worker compares the menus, and `defaults` doesn't show in one.

[defaults_test.py](defaults_test.py) compares the settings with those of vLLM's own server, without a card, given the path of a model. [seeds.py](seeds.py) shows on a card that neighbouring seeds, which the server gives to clients that send none, don't draw alike.

vLLM compiles the kernels of its sampler at the first start on a machine, with or without settings, and keeps them in the user's cache. That start takes longer and loads every core.

## Adapters

**While one row of a call uses an adapter, the whole call takes longer, also for the others.** One row is enough for that, so measure it with your model before you offer adapters beside a busy base model. A call without such a row takes no longer than without adapters.

| In the configuration | Meaning |
| --- | --- |
| `adapters` | The LoRA adapters by name, each with its folder: `{"poet": "/models/poet"}`. The folder has `adapter_config.json` and `adapter_model.safetensors`. |
| `base` | The name by which clients ask for the model without an adapter. It has to be the model's name in the worker. |

A client names the adapter as `model`. Without `model`, or with the name in `base`, it gets the model as it is, and an unknown name gets a 404. All adapters are loaded at the start and stay on the card, each with room for the largest rank of any. One that can't be used stops the start with its name. An adapter made for another model of the same shape can't be told apart, so the log shows for each which model it names and which one is served.

* **A text is never continued under another adapter.** The engine doesn't look at the adapter when it picks a text to go on from. If it picks one of another, the beginning is taken from a sequence under the right one, or else computed anew in one call, for which all others wait. That happens with the first question of an adapter that shares a long beginning with others.
* **`/v1/models` and the replies show only the model's own name.**
* **Refused:** a name with anything but printable ASCII, a quote or a backslash in it, a model in `float32`, which vLLM's kernels for adapters don't take, adapters that change the embeddings, the output layer or whole layers, `"menu": false`, `early_room` and a `speculative_config`.

[adapted.py](adapted.py) compares the next token with that of vLLM's own engine on a card, after each token of 24 replies, with adapters of random numbers.

## Shared memory

| In the configuration | Meaning |
| --- | --- |
| `share` | `true` if the sequences share the cache. Otherwise each has a fixed range for a text of full length. |
| `rows` | The most sequences in one pass, by default all. vLLM's `max_num_seqs`. |

With `share`, a sequence takes only the blocks that its text needs, so many more sequences can be open than would fit at full length. That needs an engine that keeps the sum of its texts below the memory. Other engines start only if all sequences fit at full length. The callable tells its number of blocks, less the one that vLLM keeps for itself, and the size of a block.

Sequences with a common beginning share its full blocks, and a last block that is only partly filled is copied before one of them writes to it. vLLM holds state of full length for each row, so set `rows` if there are many sequences. A call with more rows takes several passes. A sequence that has not been used for long loses its row and keeps its blocks.

## Recurrent states in host memory

For [streams.py](streams.py), with a model whose layers keep a running state. The state at the end of a chat's last prompt is needed again only when its next turn comes, but it takes as much room as many tokens.

| In the configuration | Meaning |
| --- | --- |
| `host_bytes` | How much pinned host memory to take for these states at the start. Without it they stay on the card. Each open text needs one block of the cache for each group of states. What doesn't fit stays on the card and is counted there. |
| `running` | The most texts that vLLM computes at once, by default all. The others wait until one has ended. Then only so many texts need room for a running state, and the rest of the memory holds tokens. Set it to what the engine really runs at once. |

A state is copied out once the first token of the reply is known, and its blocks are free when the copy is done. When the next turn comes, the state is copied back first, and only then does vLLM see the request. The copies run beside the computation, and no round waits for them. A state whose blocks haven't been used again is simply found there. With `counts`, the file says how many states were copied each way and how many were found.

With `times`, it also says how long the rounds took (`round_ms`) and how long a reply that goes on lay unasked after its last answer (`unasked_ms`). Each number of milliseconds stands for those from a tenth below up to it, with how many there were. `woken` counts the replies that were laid to rest and then went on. A reply is laid to rest when the engine takes fewer tokens than it was offered, or has not asked for it for 3 seconds.

### Resting chats

| In the configuration | Meaning |
| --- | --- |
| `places` | How many chats may rest outside the sequences. It needs `host_bytes`, with room for the states of the resting and of the running texts. Only an engine that sends `save` uses it. |

When the engine gives a chat's sequence to another, it names a place for the text, and the state at the end of its last prompt stays in host memory under that name until the engine names the place again. When the chat comes back, its text goes on from there, also if the client sent the reply back in other words. Its tokens stay on the card and are not counted in what the callable offers. When there is no room for all the texts that wait to begin, the chats that have rested longest give their tokens back first, and are read anew if those are used for something else. `gave_way` in `counts` says how often. A state for which host memory has no room is let go. With `counts`, `saved`, `recalled` and `no_room_to_rest` say how often, and `read_anew` counts the texts that were recalled but whose tokens were no longer all there. `back` counts the texts that go on from a prompt read before, and `reread` those of them that had to read some of it again, whatever the reason, with `reread_tokens` tokens in all. If it grows while `read_anew` doesn't, the states are gone, and `places` may be too small: a chat that never comes back keeps its place until the engine gives it to another. [shelf_test.py](shelf_test.py) checks it without a card and without vLLM.

It needs a model on one card. [host_test.py](host_test.py) checks without a card, with vLLM's own cache manager, that no state is lost, freed too early or taken for another.

## Rounds of its own for each call

For [streams.py](streams.py). vLLM computes in one round whatever is there. So a short prompt waits for the round with all running replies, even if the engine sends it in a call of its own.

| In the configuration | Meaning |
| --- | --- |
| `apart` | `true` to compute in a round only the texts of one call. Calls take turns, and one that needs more rounds, such as a long prompt, gets them between those of the others. If no call can use a round, all running texts go on as without the setting. |
| `late` | With `apart` only: `true` to decide on a round only when no call is left to plan for or the round before has ended. An engine that waits with its next call can then still put a prompt first. The card idles for as long as vLLM takes to launch. |

It changes the time of an answer only if the engine sends prompts and replies in separate calls.

[streams_test.py](streams_test.py) checks both, and the texts that come from host memory, without a card and without vLLM. An engine of a few lines, with the same limits as vLLM's, stands in for it. All answers have to be right and every call has to end, also with 150 calls open at once. With new questions that also ride in the next call, no more than four rounds may pass without an answer.

With `again`, a question that isn't read yet doesn't hold up the other texts of its call: it is told as [not ready yet](../../framework/vendor/CALLABLE.md#schemas), and so is its row in a call that was sent before the engine knew. [call.py](call.py) decides when a call can be told.

## Schemas

| In the configuration | Meaning |
| --- | --- |
| `schemas` | `true` if replies can be held to a `response_format`. Only for clients you trust |
| `thinking_ends` | The token that ends the model's thinking, such as `</think>`. [The schema starts behind it](#thoughts-and-schemas). Needed if the model's template leaves the thinking open, and the callable refuses to open without it. |
| `schema_seconds` | How long a schema may take to compile before its requests fail, and how long one request may wait for its masks in all, 60 by default |

vLLM turns the value into a grammar, checks it, and compiles it with xgrammar beside the running calls. A schema that xgrammar cannot use fails, and the log has the kind of error. The reason itself can quote the schema, so it is only written with [`CALLABLE_MESSAGES=1`](../process/README.md#failure). **xgrammar writes some warnings to stderr itself, and a few quote the whole `pattern`:** one with a lookahead, or with `^` or `$` in the middle. It has no switch for that. If a client's patterns must not get into your log, leave those lines out where you collect it. With more than one card, vLLM's worker processes also write whole error messages through vLLM's own log.

xgrammar accepts some keywords that it does not apply, such as `not` or a misspelt one. The reply may break that part of the schema, and the log [names the keyword](#what-a-schema-may-say).

A compile that has begun cannot be stopped, and only `schema_threads` of them run at once, 4 by default. As many schemas that never finish keep every new one waiting until it fails, and a client could send such schemas on purpose. **So set `schemas` only for clients you trust.** An entry has room for 32,000 words of settings, and a schema takes one word a byte.

The mask is applied before the choice. Four threads fill the masks. A call waits a few milliseconds for them, and only for schemas whose last filling was quick. If nothing in a call could go on without them, it waits a little longer, and for any schema. An entry whose mask isn't there yet is not ready and asks again, and all others go on. [filling.py](filling.py) keeps the order: quick schemas go first, and new or slow ones share one thread. Where a rule lets any text follow, as between the calls of a `structural_tag`, a quick mask doesn't count towards its trial, and doesn't wait for it either. If the last token of a row is still to come, the pass runs at once and the choice of the whole call waits for the call before it. A piece of a long prompt that ends before the reply begins needs no schema, so it is read and answered while the schema compiles. Only the piece that ends the prompt has to ask again. A schema that turns out unusable fails at the next piece. From then on its entries are left out of every pass and fail at once, so a prompt that is sent again isn't read for nothing. [schemas_test.py](schemas_test.py) tests the grammars without a card, given the path of a tokenizer. [pieces_test.py](pieces_test.py) does the same for a long prompt beside running replies, with a made-up vLLM. [shaped.py](shaped.py) needs a card and a configuration.

**A text with a `minLength`, `maxLength` or `pattern` can hold no quote, no backslash and no line break,** not even escaped, because xgrammar's grammars for these have no escapes. If a text needs them, leave the keyword out and check it in the client. A `pattern` that allows any text, `^[^]*$` or `^[\s\S]*$`, is left out by the callable, so nothing is lost there. In all others `[^]`, any character in JavaScript, is written as `[\s\S]`.

**A reply under a schema can be read as JSON.** xgrammar would let raw tabs and other control characters into a text that has a `minLength` or `maxLength`, and no strict reader takes those. The callable leaves out every token that holds one, except line breaks. Between the calls of a `structural_tag` tabs are still allowed. If no token is left, as under a `pattern` that asks for a tab, the request fails and the log says so.

A character outside the printable ASCII range in a `pattern`, such as `é`, would switch off what keeps bare quotes and backslashes out of the whole text. So the callable writes it as `\u00e9` before xgrammar reads the pattern, also in the names of `patternProperties` and inside a `structural_tag`. The text can then hold no quote, no backslash and no line break, as under any other `pattern`. If two names of `patternProperties` would become the same, both stay as they are. vLLM refuses such a schema, and inside a `structural_tag` the log names it.

**Still open:** under the formats `json-pointer` and `relative-json-pointer`, and under a `pattern` that asks for a line break, a raw line break can get into a text. A `pattern` that asks for a quote or a backslash, such as `^a"b$`, gets it without the backslash that JSON wants before it, so the reply can't be read. The log says so.

**What a client can still do on purpose:** keep new schemas waiting, other clients' too, until some of them fail with a reason in the log. Replies that are being written go on, and so do requests without a schema. A limit on how much each client may send belongs [in front of the server](../../PROXY.md).

**A guess may never change what a client gets.** Whoever changes how guesses and masks work together can check it by that. An answer behind a guess counts only if the model chose every guess before it, and a mask that is empty behind a wrong guess fails nobody. Only [rounding](../../framework/vendor/CALLABLE.md#what-the-answers-depend-on) can still make a difference.

### What a schema may say

vLLM refuses five things in a schema that xgrammar can't apply: `multipleOf`, the array keywords `uniqueItems`, `contains`, `minContains` and `maxContains`, a `format` it doesn't know, a `pattern` or `format` beside a length, and some mixtures of keywords for the names of properties and of several `allOf`. The callable refuses them too, with two exceptions:

* **A length that the `format` holds anyway is left out,** such as `"minLength": 1` beside `uri`, which Pydantic sends for a web address. The reply still keeps the whole schema. [patterns.py](patterns.py) has the shortest and longest text of each format.
* **A `format` it doesn't know, beside a `pattern` that the grammar can hold,** is left out and named in the log. The pattern holds the reply.

Neither holds with `$ref`, `anyOf`, `oneOf`, `allOf`, `enum` or `const` in the same object. xgrammar then reads only that keyword, and nothing would hold the format, the pattern or the length.

Inside a `structural_tag` it leaves lengths as they are, refuses nothing of this, and only names it in the log.

**xgrammar passes over much more without a word,** such as `not`, `if`, `dependentRequired`, a limit beside `$ref` or a misspelt name. Such a schema is served, but a reply may break it. The callable then writes one line for the schema to stderr, with the names of the keywords that don't hold. It never writes what the client made up itself.

This does hold a reply, with its `type` beside it:

| `type` | What holds a reply |
| --- | --- |
| `string` | `maxLength`, `minLength`; or `pattern`; or `format` |
| `integer` | `exclusiveMaximum`, `exclusiveMinimum`, `maximum`, `minimum` |
| `number` | `exclusiveMaximum`, `exclusiveMinimum`, `maximum`, `minimum` |
| `boolean` | the type itself |
| `null` | the type itself |
| `array` | `items`, `maxItems`, `minItems`, `prefixItems`, `unevaluatedItems` |
| `object` | `additionalProperties`, `maxProperties`, `minProperties`, `properties`, `required`, `unevaluatedProperties`; or `patternProperties`; or `additionalProperties`, `propertyNames` |

* **By themselves:** `enum` and `const`, also with a `type` that fits; `anyOf`; `$ref` to a schema within this one, such as an entry of `$defs`, a property, or the whole; `allOf` with one schema; `oneOf` if no value fits two of its schemas.
* `required` only for names that `properties` has, `patternProperties` with one pattern, `propertyNames` with only a pattern or the type `string`, and not beside `"additionalProperties": false`.
* Words that only describe, such as `title`, may stand anywhere, and so may `nullable`: the grammar then never allows `null`, which breaks no rule.
* A `pattern` holds the whole string, as if it began with `^` and ended with `$`. Lookaheads don't hold.

[keywords.py](keywords.py) is this list, and the table is made from it. [keywords_test.py](keywords_test.py) needs no card. It shows for each keyword that vLLM's grammar refuses a text that breaks it, and lets the grammar write texts for random schemas, which `jsonschema` judges. Run it again with every new version of vLLM or xgrammar.

### Thoughts and schemas

With `thinking_ends`, each request decides by its own prompt whether the reply still thinks. The last sign in the prompt's last turn counts:

| The prompt | The schema |
| --- | --- |
| closes the thinking | binds from the reply's first token |
| opens it | starts behind the token that ends the thinking |
| does neither | binds at once, but the first token may also open a thought. Then it starts behind that thought. |

An end token before the reply ends the turn, so the thoughts of earlier turns don't count. The token that opens the thinking is found by its name, `<think>` for `</think>`. The callable refuses to open if there is none.

## A trained guesser

A draft head is a small network trained to guess the next tokens of one model. Name it as in vLLM:

```json
"engine": {"speculative_config": {"method": "eagle3", "model": "RedHatAI/Qwen3-8B-speculator.eagle3", "num_speculative_tokens": 3}}
```

vLLM's own code runs it after each pass, from the last right token on. The guesses go out [in the report](../../framework/vendor/CALLABLE.md#settings-stores-and-reports), and an engine that reads them, such as [learned](../../framework/first/selections/learned), sends them back to be checked. The model's answers don't depend on them. In `bfloat16` a reply can still part from one without guesses, because several tokens in one pass are rounded otherwise than one at a time, whoever guessed them.

* **It refuses to open** with any kind of head but `eagle3`, with a head of another hidden size or vocabulary, with one whose file lacks a layer, and with one made for another model, if both names are published ones. Otherwise it prints both names. The engine can't notice a missing head: every reply stays right and only takes longer.
* If the head fails during a call, that costs guesses and no answer. The error is on stderr, and the texts of that call have no guesses until they are computed anew. The same goes for copies of them. After three failures in a row the head is not called any more.
* Copies between sequences and [texts in host memory](#texts-in-host-memory) include what the head computed. It does not work with [`share`](#shared-memory) yet.

[drafted.py](drafted.py) tests this on a card and says how many tokens a step brings.

**A `pattern` and a `format` side by side:** xgrammar holds only one of them. It would drop the pattern without a word. zod 4 sends such pairs for `email`, `uuid`, `datetime`, `date`, `ipv4` and `ipv6`. For these the callable leaves out the `format`, and zod's stricter pattern holds the reply. It knows them letter for letter, from [zod.py](zod.py), a list of the patterns that zod 4.6.7 writes. With any other pattern the format stays and holds the reply as before, and the pattern does not, so a client has to check that pattern itself. Holding both would take one regex that joins the two. For some patterns that takes many seconds, during which the other requests wait too. A format that vLLM refuses is left out if the grammar can hold the pattern beside it.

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

**It helps when replies guess and few new questions come in.** When many do, more prepared passes are thrown away, and that can cost more time than the others save, the more so with a large model.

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

To compare replies, `"dtype": "float32"` is not enough with `TRITON_ATTN`. Triton multiplies `float32` matrices in the shorter TF32 format where the device has it, so the same text can still part between two runs where two tokens are almost level. Set `TRITON_F32_DEFAULT=ieee` in the command as well.

## SGLang

There is no SGLang callable. To write one, provide `open` and `forward` as [process](../process/README.md) describes. Inside, build SGLang's model runner without its scheduler and give each sequence a fixed range of token slots in its memory pool. For every call, build a forward batch whose tokens, positions and slots cover the new tokens of each row, run it, and take the logits at all positions rather than the last. For `moves`, copy the slots. The radix cache is not needed, since the worker decides what stays resident. None of this has been checked against SGLang's source.
