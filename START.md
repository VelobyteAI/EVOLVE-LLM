# Start a server

From nothing to Qwen3-0.6B behind an OpenAI-style endpoint, computed by vLLM on one NVIDIA GPU. Run the blocks in one shell, in order.

You need Linux on x86-64 with AVX2, `gcc`, `g++`, `jq`, `zstd`, [`uv`](https://docs.astral.sh/uv/) and [`gh`](https://cli.github.com/), signed in with `gh auth login`. Keep about 20 GB of disk free. The settings below use about 4 GB of the GPU.

## 1. Fetch

```bash
git clone --recurse-submodules https://github.com/VelobyteAI/EVOLVE-LLM && cd EVOLVE-LLM
export WORK=$HOME/evolve-llm-work && mkdir -p "$WORK/layouts" "$WORK/image"
export RATTLE_SDK=$WORK/toolchain RATTLE_LAYOUTS=$WORK/layouts EVOLVE_HOME=$WORK/proofs
export NORMALIZATION_TABLES=$WORK/unicode-normalization-alignments-0.1.12/src/tables.rs

evolve/evolve toolchain "$RATTLE_SDK" VelobyteAI/EVOLVE
git init --quiet "$WORK/rattle"
git -C "$WORK/rattle" fetch --quiet --depth 1 https://github.com/anthropics/rattle 3237c1496bb7566637d2bacf51c67d8c984d4e56
git -C "$WORK/rattle" checkout --quiet FETCH_HEAD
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
RATTLE_SOURCE=$WORK/rattle/rattle RUN_RESULTS_DIR=$RATTLE_LAYOUTS framework/tools/layouts
callables/build build/callables
SERVE_CONFIG=configs/qwen3-gpu-vllm-small.json RUN_RESULTS_DIR=$WORK/image framework/first/build
```

The last line proves the engine and links it. From nothing that takes about ten minutes on 16 cores, and `proofs` grows past 1 GB.

## 3. Serve

```bash
./serve "$WORK/image" configs/qwen3-gpu-vllm-small.json
```

It prints `ready` and its address. The first start can take several minutes, because vLLM compiles parts of itself, and `serve` says nothing of its own until then. Interrupt it to stop. It finishes the replies under way first.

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

| Field | Accepted |
| --- | --- |
| `model` | Exactly the name above |
| `messages` | An optional `system` message, then `user` and `assistant`, ending with `user`. `content` is a string. |
| `max_tokens` | Up to `max_tokens` of the configuration. The prompt and the reply together have to fit `context`. |
| `stream` | `true` or `false` |
| `temperature` | Only 0. Every reply is greedy, also without the field. |
| `stop` | One string of up to 64 bytes |

Anything else gets status 400 with the message `bad request`, which does not say what was wrong. That includes `top_p`, `seed`, `tools`, `response_format`, `stream_options` and `max_completion_tokens`, which many programs send by themselves. The only path is `POST /v1/chat/completions`. There is no list of models and no health check.

## Change something

| Setting | Needs |
| --- | --- |
| `port`, and everything under `callable` | No proof. Make the files that carry them again, as below. |
| `capacity`, `context`, `max_tokens`, `default_tokens` | The last line of step 2 again, into an empty directory. The model's cache has to hold `capacity` times `context` tokens, about 115 KB each for this model. Raise `kv_cache_memory_bytes` with them. |
| Another model | A profile in [`models`](models) |

```bash
mkdir "$WORK/other"
"$ASSET_PYTHON" -I -S framework/tools/profile.py configs/YOURS.json "$WORK/other"
cp "$WORK/image/offline.verdict" "$WORK/other/"
./serve "$WORK/other" configs/YOURS.json
```

`gpu_memory_utilization` is only a check here: vLLM refuses to start if less than that share of the card is free.

The server listens on 127.0.0.1 only and has no keys. Put a proxy in front of it to reach it from elsewhere.
