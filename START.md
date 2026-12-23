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
git clone --filter=blob:none --no-checkout https://github.com/anthropics/rattle "$WORK/rattle"
git -C "$WORK/rattle" checkout --quiet 3237c1496bb7566637d2bacf51c67d8c984d4e56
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

## 3. Serve

```bash
./serve "$WORK/image" configs/qwen3-gpu-vllm-small.json
```

It prints `ready` and its address once vLLM has loaded the model.
