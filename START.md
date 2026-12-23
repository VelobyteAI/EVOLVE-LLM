# Start a server

From nothing to Qwen3-0.6B behind an OpenAI-style endpoint, computed by vLLM on one NVIDIA GPU. Run the blocks in one shell, in order.

**Building takes 3 minutes on a quiet machine with 16 cores and took 11 on a busy one**, because it proves the engine. The first start takes another 2 to 4 minutes. The downloads come to about 14 GB on disk.

You need Linux on x86-64 with AVX2, `gcc`, `g++`, `jq`, `zstd`, [`uv`](https://docs.astral.sh/uv/) and [`gh`](https://cli.github.com/), signed in with `gh auth login`. Keep about 20 GB of disk free. The settings below use about 4 GB of the GPU.

## 1. Fetch

```bash
git clone --recurse-submodules https://github.com/VelobyteAI/EVOLVE-LLM && cd EVOLVE-LLM
export WORK=$HOME/evolve-llm-work && mkdir -p "$WORK/image"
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
callables/build build/callables
SERVE_CONFIG=configs/qwen3-gpu-vllm-small.json RUN_RESULTS_DIR=$WORK/image framework/first/build
```

The last line proves the engine and links it. `proofs` grows to about 1 GB and shortens the next build.

GitHub can do it as well. Push a branch called `build/NAME` with [the engine](framework/first/welcoming-log) you want, and with your configuration as `SERVE_CONFIG` in [the workflow](.github/workflows/build.yml). It keeps the worker for a week as the artifact `worker`. Then make it ready for your machine [as below](#change-something), with the downloaded `offline.verdict`.

## 3. Serve

```bash
./serve "$WORK/image" configs/qwen3-gpu-vllm-small.json
```

It prints `ready` and its address. The first start can take several minutes, because vLLM compiles parts of itself, and `serve` says nothing of its own until then. Interrupt it to stop. It finishes the replies under way first. Once a minute has passed in which no request was being worked on and nothing was sent, it lets go of whoever is still there: clients with half a request, or who do not take their reply. From then on it refuses new clients at once, so that they can go elsewhere.

To restart without refusing anybody, start the new server as soon as the old one is told to stop. It can take the same port while the old one finishes. Clients who connect then wait until its model is loaded. Both models have to fit on the card meanwhile. Where they do not, start the new one after the old one has ended, and clients are refused in between.

The server listens on this machine only. A client who makes no room for the rest of its reply for 10 minutes is cut (`patience` in [the configuration](README.md#configuration)). Someone who does take their reply steadily is cut as well if they take less than about 1,000 bytes a second while a megabyte or more waits for them: the system sees that there is room again only after a large piece has been read. There is no time limit for a client who has not finished asking. 512 clients who send half a request keep everybody else out. If others than yourself are to reach it, put a proxy in front that passes on whole requests only and limits how long a client may take.

nginx passes on whole requests by itself. It needs these lines beside `proxy_pass`:

```nginx
proxy_http_version 1.1;
proxy_set_header Host localhost;
proxy_buffering off;
proxy_read_timeout 1h;
```

| Without the line | What happens |
| --- | --- |
| `proxy_http_version` | nginx before 1.29.7 speaks HTTP/1.0, and every request gets status 404 |
| `proxy_set_header` | With an underscore in the name of an `upstream`, every chat request gets status 400 |
| `proxy_buffering` | A stream comes late and in lumps |
| `proxy_read_timeout` | A client gets status 504 if nothing comes for a minute, as when it waits for its turn or for a long reply that isn't streamed |

Tried with nginx 1.24.0 and 1.29.7. A client that leaves is noticed through nginx, too. [What the server refuses](framework/first/README.md#requests-that-are-refused-for-their-form) without a proxy is no trouble behind these lines, except for its limits.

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

Ordinary OpenAI programs work: `messages` with text, `stream`, `stop` with one string, and `max_tokens` or `max_completion_tokens` up to `max_tokens` of the configuration. The prompt and the reply together have to fit `context`. `GET /v1/models` and `GET /health` answer. [The full list](framework/first/README.md#an-engine-for-ordinary-clients) says what is ignored and what is refused by name, `tools` for example.

With the engine built in step 2, every reply is the model's most likely one. A `temperature` above 0 is refused, unless the configuration has `"always_greedy": true` before you build. Then such requests are answered as at temperature 0. Many programs send a temperature by themselves.

An engine for [`conversing`](framework/first/README.md#an-engine-for-chat-behind-veils) passes the temperature on to a callable that offers one, as [vLLM's](callables/vllm/README.md) does. `always_greedy` contradicts that, so with both the worker does not start and says why. To have greedy replies from such a callable, put `"menu": false` into its `config`.

## Change something

| Setting | Needs |
| --- | --- |
| `port`, and everything under `callable` | No proof. Make the files that carry them again, as below. |
| A newer version of this repository | Everything from step 2 again. The worker, the callables and `callable.conf` have to come from one version. |
| `capacity`, `context`, `max_tokens`, `default_tokens` | The last line of step 2 again, into an empty directory. The model's cache has to hold `capacity` times `context` tokens, about 115 KB each for this model. Raise `kv_cache_memory_bytes` with them. `context` can be at most 1,048,566: above that the proof says nothing, and the server doesn't start. |
| Another model | A profile in [`models`](models) |
| Another engine | A name from [`framework/first/selections`](framework/first/selections), where a page says what each is for and how to compare it with this one |

```bash
mkdir "$WORK/other"
"$ASSET_PYTHON" -I -S framework/tools/profile.py configs/YOURS.json "$WORK/other"
cp "$WORK/image/offline.verdict" "$WORK/other/"
./serve "$WORK/other" configs/YOURS.json
```

### A store for texts that come back

With more conversations than `capacity`, a returning one is computed again from its start, unless its text was stored. That takes a callable with a store and an engine that uses it. So far only [the callable for `transformers`](callables/torch/README.md) has one: put `"places": 32` into its `config`, and look there for the memory that takes. A chat takes a new place at every turn and its older ones stay until places run out, so count turns, not chats. A store pays when computing a text again costs more than copying its state, as with large models and long texts. A model as small as this one gets no faster by it. The engine needs `(storing.storing BACK (shelved.shelved ground (min_write_back.min_write_back 64 32) least_recent.least_recent))` in place of its back `BACK`, which is the last part of [the selection](framework/first/welcoming-log). Then build again.

### Two copies of the model

Make `callable` a list of two objects, each like the one that is there now. To give each its own GPU, begin its `command` with `"env", "CUDA_VISIBLE_DEVICES=0"` and `"env", "CUDA_VISIBLE_DEVICES=1"`. Each copy gets the same back as the default. The front is the one of [`conversing`](framework/first/README.md#an-engine-for-chat-behind-veils), so a few answers differ from the default, such as the error for a prompt that is too long. We have tried two copies with a made-up model on one machine, not on two GPUs.

Build with `PROBLEM=spreading SELECTION=framework/first/spreading-log` before the last line of step 2. Every copy needs `capacity` sequences. A copy whose process dies is started again, and its requests only take longer. If it is lost for good, the others take over its requests, and nobody gets an error. But if that was the first copy, the server takes no new requests, finishes the ones it has and stops. [What clients see then](framework/first/README.md#more-than-one-callable). With the default engine, the server refuses two copies at the start with exit 9.

A callable that isn't the model itself, such as [`ngram`](callables/ngram/README.md), gets `"trusted": false`. [What that means](framework/first/README.md#more-than-one-callable).

`gpu_memory_utilization` is only a check here: vLLM refuses to start if less than that share of the card is free.

The server listens on 127.0.0.1 only and has no keys. Put a proxy in front of it to reach it from elsewhere.
