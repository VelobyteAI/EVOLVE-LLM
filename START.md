# Start a server

From nothing to Qwen3-0.6B behind an OpenAI-style endpoint, computed by vLLM on one NVIDIA GPU. Run the blocks in one shell, in order.

**Building takes 3 minutes on a quiet machine with 16 cores and took 11 on a busy one**, because it proves the engine. The first start takes another 2 to 4 minutes. The downloads come to about 14 GB on disk.

You need Linux on x86-64 with AVX2, `gcc`, `g++`, `jq`, `zstd`, [`uv`](https://docs.astral.sh/uv/) and [`gh`](https://cli.github.com/), signed in with `gh auth login`. Keep about 20 GB of disk free. The settings below use about 4 GB of the GPU.

## 1. Fetch

```bash
git clone --recurse-submodules https://github.com/VelobyteAI/EVOLVE-LLM && cd EVOLVE-LLM
export WORK=$HOME/evolve-llm-work && mkdir -p "$WORK/worker"
export RATTLE_SDK=$WORK/toolchain EVOLVE_HOME=$WORK/proofs
export NORMALIZATION_TABLES=$WORK/unicode-normalization-alignments-0.1.12/src/tables.rs

evolve/evolve toolchain "$RATTLE_SDK" VelobyteAI/EVOLVE
curl -fsSL https://static.crates.io/crates/unicode-normalization-alignments/unicode-normalization-alignments-0.1.12.crate | tar -xz -C "$WORK"

uv python install 3.14
export ASSET_PYTHON=$(uv python find 3.14)
uv venv --python 3.12 "$WORK/vllm"
uv pip install --python "$WORK/vllm/bin/python" vllm==0.34.0 openai
export PATH=$WORK/vllm/bin:$PATH
hf download Qwen/Qwen3-0.6B --revision c1899de289a04d12100db370d81485cdf75e47ca
```

## 2. Build

```bash
RUN_RESULTS_DIR=$WORK/worker framework/first/build
./prepare "$WORK/worker" configs/qwen3-gpu-vllm-small.toml "$WORK/image"
```

The first line proves the engine and links it. The second makes everything that the worker needs for this configuration. If something is missing on the machine, it lists all of it, says how to get it, and changes nothing. `proofs` grows to about 1 GB and shortens the next build.

The engine is the one in [`conversing-log`](framework/first/conversing-log). It sends the next call before the last one is answered, if the callable allows that. Its promise then assumes that the callable answers only with tokens of the model's vocabulary. A callable that runs through [`process`](callables/process/README.md), as vLLM's does, is given up at its first answer outside. A library of your own has to keep to it by itself. The engine in [`welcoming-log`](framework/first/welcoming-log) assumes nothing of the kind and takes no settings. To build that one, put `PROBLEM=welcoming SELECTION=framework/first/welcoming-log` in front of `framework/first/build`.

GitHub can do it as well. Push a branch called `build/NAME` with [the engine](framework/first/conversing-log) you want as `SELECTION` in [the workflow](.github/workflows/build.yml), and its problem as `PROBLEM`. It needs nothing of your configuration, since one worker serves them all. It keeps the worker for a week as the artifact `worker`. Then only the second line is left to run here, with the downloaded `offline.verdict` in place of `$WORK/worker`.

## 3. Serve

```bash
./serve "$WORK/image" configs/qwen3-gpu-vllm-small.toml
```

It prints `ready` and its address. The first start can take several minutes, because vLLM compiles parts of itself, and `serve` says nothing of its own until then. Interrupt it to stop. It finishes the replies under way first. Once a minute has passed in which no request was being worked on and nothing was sent, it lets go of whoever is still there: clients with half a request, or who do not take their reply. From then on it refuses new clients at once, so that they can go elsewhere.

To restart without refusing anybody, start the new server as soon as the old one is told to stop. It can take the same port while the old one finishes. Clients who connect then wait until its model is loaded. Both models have to fit on the card meanwhile. Where they do not, let the new one follow the old one:

```bash
./serve "$WORK/other" configs/YOURS.toml "$OLD"
```

`$OLD` is the process of the `serve` that runs now, under the same address and port. The new one looks at its worker and configuration first. Then it takes the clients who connect from now on, tells the old one to stop, and starts when that one has finished its replies. Until then clients wait and nobody is refused, unless more than `queue` wait: then whoever has waited longest gets a 503 whose `Retry-After` is `back_ms`. If the new worker doesn't start, the old one is gone all the same, and whoever waits is cut off. To keep them, open the socket yourself, as follows.

Whoever starts servers from a program can open the socket and lend it, by the convention of `LISTEN_FDS`: the socket is descriptor 3, `LISTEN_FDS` is 1 and `LISTEN_PID` is the process of `serve`. Bind it to the `address` and `port` of the configuration, and do nothing else with it: `serve` sets it up like its own. To follow another server, set `SO_REUSEPORT` before you bind it, and name `$OLD` as above. Keep the socket open until `ready`. From `listening` on, clients wait in it. The server before it goes on for one more second, for clients that had connected to it and haven't sent their request yet. If the new server ends after that and before `ready`, start any other on the same socket, such as the old one again without `$OLD`, once that has ended: whoever waited still waits there and is answered. If it ends before `listening`, the old one was not told to stop and goes on. After `ready` it counts as running: if its callable breaks then, even at once, its socket may end with it and whoever waits is cut off. Open a new socket for each change, since a server that stops ends its socket for everybody who holds it.

The server listens on this machine only. [To let others reach it](PROXY.md), put a proxy in front and, if that is on another machine, set `address` in [the configuration](README.md#configuration).

A client who makes no room for the rest of its reply for 10 minutes is cut (`unread_ms`). Someone who does take their reply steadily is cut as well if they take less than about 1,000 bytes a second while a megabyte or more waits for them: the system sees that there is room again only after a large piece has been read. There is no time limit for a client who has not finished asking.

## 4. Ask

In another shell, with the same `WORK`:

```bash
"$WORK/vllm/bin/python" - <<'PY'
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8080/v1", api_key="none")
question = [{"role": "user", "content": "What is the capital of France?"}]
for part in client.chat.completions.create(model="Qwen/Qwen3-0.6B", messages=question, max_tokens=64, stream=True):
    print(part.choices[0].delta.content or "", end="", flush=True)
print()
PY
```

## What a request may say

Ordinary OpenAI programs work: `messages` with text, `stream`, `stop` with one string, and `max_tokens` or `max_completion_tokens` up to `max_tokens` of the configuration. The prompt and the reply together have to fit `context`. `GET /v1/models` and `GET /health` answer. [The full list](framework/first/README.md#an-engine-for-ordinary-clients), with [what is different here](framework/first/README.md#an-engine-for-chat-behind-veils), says what is ignored and what is refused by name, `tools` for example.

A request without a `temperature`, or with 0, gets the model's most likely reply. **vLLM's own server does otherwise without one:** unless it's started with `--generation-config vllm`, it takes what the request leaves out from the model's `generation_config.json`, by reading vLLM 0.34.0. For Qwen3-0.6B and the DeepSeek distill that's a `temperature` of 0.6 and a `top_p` of 0.95, for Qwen3-0.6B a `top_k` of 20 too. It fills in each one by itself, so a request that sends only a `temperature` gets other replies there as well. If you change over from it and want replies of that kind, put `defaults = "model"` into [the vLLM callable's configuration](callables/vllm/README.md#settings), which does the same for every request, or send all of these fields. It's off unless you set it, and it doesn't go with an engine for `welcoming`, such as `smooth`. In `bfloat16` the same request can still get different replies, because [other calls round differently](framework/vendor/CALLABLE.md#what-the-answers-depend-on). The engine built in step 2 passes a temperature above 0, `top_p`, `top_k`, `min_p` and `seed` on to a callable that takes them, as [vLLM's](callables/vllm/README.md#settings) does. Many programs send a temperature by themselves.

To have the most likely reply always, put `menu = false` into `[callable.config]` and `always_greedy = true` into `[requests]`. With `always_greedy` alone the worker doesn't start and says why. With `menu = false` alone, a temperature above 0 is refused.

### If you have served with these steps before

Step 2 used to build the engine for `welcoming`. You can [still build it](#2-build). With the present one, this is different:

* A `temperature` above 0 used to be refused. Now it is passed on to a callable that takes it, and so are `top_p`, `top_k`, `min_p` and `seed`, which used to be ignored.
* `always_greedy` beside such a callable keeps the server from starting, unless the callable has `menu = false`.
* If you set `SELECTION` to an engine for `welcoming`, such as [`drawing-log`](framework/first/drawing-log), set `PROBLEM=welcoming` too.
* Without `max_tokens`, a reply may still have `default_tokens` tokens. If `context` leaves fewer after the prompt, it gets those. Such a request used to be refused.

## Change something

| Setting | Needs |
| --- | --- |
| Everything under `[clients]` and `[maximums]`, `request_bytes`, `always_greedy` | A restart |
| Everything under `[[callable]]` | No proof. Make the files that carry it again, as below. |
| A newer version of this repository | Everything from step 2 again. The worker, the callables and `callable.conf` have to come from one version. |
| `capacity`, `context`, `max_tokens`, `default_tokens` | A restart. [How many places to set](#how-many-places). The model's cache has to hold `capacity` times `context` tokens, about 115 KB each for this model. Raise `kv_cache_memory_bytes` with them. `context` can be at most 1,048,566: above that the proof says nothing, and the server doesn't start. With many replies at once and texts of tens of thousands of tokens, the engine itself takes noticeably longer between two calls of the model, because it copies the texts at every step. This doesn't show with short and medium texts, and it's being worked on. |
| Another model | A profile in [`models`](models). [Derive one](#a-model-without-a-profile) if it has none. No proof. Make the files that carry it, as below. |
| Another engine | A name from [`framework/first/selections`](framework/first/selections), where a page says what each is for and how to compare it with this one |

```bash
./prepare "$WORK/worker" configs/YOURS.toml "$WORK/other"
./serve "$WORK/other" configs/YOURS.toml
```

### How many places

`capacity` is the number of places: how many requests the model works on at once. All others wait. If the card has room for more, a low number leaves it unused.

**Places = the memory for texts, in tokens, divided by `context`.** With the default engine every place is kept free for a text of full length. So the number depends on the longest text you allow, not on how long texts usually are. **Half the `context` gives twice the places** in the same memory.

* **No more than there are requests at once.** Further places don't make those faster. A free one only keeps its last text, so that the chat's next turn needn't be computed again.
* **No more than 64.** Beyond that nobody has measured yet how long our engine itself takes between two calls of the model.
* **With too few, a long prompt can wait very long.** Of the requests that wait, the default engine takes those with the least left to read first. So if short ones keep coming while all places are taken, a long prompt may only come in once every reply that is older than it is done, and several long ones go in one after another. It isn't forgotten, but nothing says how long that takes. An engine with [`first_come`](library/engine/first_come) in place of `shortest_prefill` takes them as they arrive.
* **Too many are refused:** [vLLM's callable](callables/vllm/README.md) doesn't start then, and says how much of its cache is missing.

This has been measured with one large model on one card, and only with 16 and 40 places. There, 40 places wrote clearly more in the same time than 16, and replies in new conversations were finished sooner. The price: with many long prompts at once, the first token of a reply came somewhat later. Try it with your own model and requests.

### A model without a profile

```bash
hf download Qwen/Qwen3-1.7B
./derive ~/.cache/huggingface/hub/models--Qwen--Qwen3-1.7B/snapshots/* qwen3-1.7b answer
```

`derive` reads the model's own files and writes `models/qwen3-1.7b.json`, the name that `model` in the configuration then takes. That is a small file if the model belongs to a [family that is known](README.md#configuration), as this one does. Otherwise `derive` writes the family's file as well. Where a template offers the choice, say `think` or `answer`: whether the model thinks before it replies. Leave the word out, and it shows you both.

It compares the profile with the model's own template and tokenizer on 5,000 random conversations and writes one only if all tokens are the same. **That is no proof.** A rule of the template that none of the conversations touched goes unseen. The last line, and `derived` in the file of a new family, name the orders of messages that the server will refuse. For Qwen3.6 those are the ones with a system message anywhere but at the start.

Qwen3-1.7B and Qwen2.5-0.5B have been served with vLLM this way, from their own files to sensible answers. For Qwen3 and Qwen2.5 in other sizes, Qwen3.6, Ornith 1.0 and Llama 3.1, `derive` writes a profile too, but we haven't run those models.

Many models are refused, mostly because their tokenizer splits text in a way that our packages don't know, such as those of Gemma, gpt-oss and DeepSeek-R1. Llama 3.2 is refused because its template writes the date into the prompt. Then `derive` says why and writes nothing.

### A store for texts that come back

With more conversations than `capacity`, a returning one is computed again from its start, unless its text was stored. That takes a callable with a store and an engine that uses it. [vLLM's](callables/vllm/README.md#texts-in-host-memory) and [the one for `transformers`](callables/torch/README.md) have one: put `places = 32` into its `config`, for vLLM's also `store_bytes`, and look there for the memory that takes. A chat takes a new place at every turn and its older ones stay until places run out, so count turns, not chats. A store pays when computing a text again costs more than copying its state, as with large models and long texts. A model as small as this one gets no faster by it. For a large model, [`coming_back`](framework/first/selections/coming_back) is a whole engine with a store. Any other engine needs `(storing.storing BACK (shelved.shelved ground (min_write_back.min_write_back 64 32) least_recent.least_recent))` in place of its back `BACK`, which is the last part of [the selection](framework/first/conversing-log). Then build again.

### Two copies of the model

Write two `[[callable]]` tables, each like the one that is there now. To give each its own GPU, begin its `command` with `"env", "CUDA_VISIBLE_DEVICES=0"` and `"env", "CUDA_VISIBLE_DEVICES=1"`. Each copy gets the back that [`spreading-log`](framework/first/spreading-log) names. That can be another than in the engine of step 2. The front is the same. We have tried two copies with a made-up model on one machine, not on two GPUs.

Build with `PROBLEM=spreading SELECTION=framework/first/spreading-log` in step 2, in front of `framework/first/build`. Every copy needs `capacity` sequences. A copy whose process dies is started again, and its requests only take longer. If it is lost for good, the others take over its requests, and nobody gets an error. But if that was the first copy, the server takes no new requests, finishes the ones it has and stops. [What clients see then](framework/first/README.md#more-than-one-callable). With the default engine, the server refuses two copies at the start with exit 9.

A callable that isn't the model itself, such as [`ngram`](callables/ngram/README.md), gets `trusted = false`. [What that means](framework/first/README.md#more-than-one-callable).

`gpu_memory_utilization` is only a check here: vLLM refuses to start if less than that share of the card is free.

The server has no keys. [Put a proxy in front of it](PROXY.md) to let others reach it.
