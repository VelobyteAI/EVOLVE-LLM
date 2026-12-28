# Callables

Each folder supplies a computation through [the interface](../framework/vendor/CALLABLE.md). The worker knows only the library and the configuration it is given.

| Folder | What it hides |
| --- | --- |
| [process](process/README.md) | How a call reaches a computation in another process |
| [torch](torch/README.md) | How a Hugging Face model runs |
| [vllm](vllm/README.md) | How vLLM's engine runs a model, and what SGLang would need |
| [ngram](ngram/README.md) | A drafter without a model |
| [meter](meter/README.md) | How the work that a callable is asked for is counted |
| [check](check/README.md) | How any of these is tested |

`callables/build DIRECTORY` writes `process.so`, `ngram.so`, `meter.so` and `check` there. It needs a C11 and a C++20 compiler and glibc 2.34 or later. If they are there from the same sources and compilers, it leaves them alone.

To add your own, export the three functions from a shared library, or write a Python file for [process](process/README.md). Then run the checker on it with the limits you mean to serve.

## Configurations for GPU nodes

**The first two have never been run.** No GPU was available where they were written. Treat them as starting points. The third has served a model on one card.

| Configuration | What it asks for |
| --- | --- |
| [deepseek-r1-distill-gpu.toml](../configs/deepseek-r1-distill-gpu.toml) | DeepSeek-R1-Distill-Qwen-1.5B through [torch](torch/README.md) on `cuda:0` in `float32` |
| [qwen3-gpu-vllm.toml](../configs/qwen3-gpu-vllm.toml) | Qwen3-0.6B through [vLLM](vllm/README.md) in `bfloat16` |
| [qwen3-gpu-vllm-16.toml](../configs/qwen3-gpu-vllm-16.toml) | The same with 16 sequences and compiled graphs, for a card with 12 GB |

[The contract's own](../contract/settings.toml) uses the torch callable on a CPU, which is what the checks here have run.

To try several workers without loading the model each time, [let it stay](process/README.md#a-model-that-stays).

Before you use one on a node:

1. Download the model at the `revision` in its [profile](../models). The files listed there must match its hashes. Point `assets` at them if they are not in the default Hugging Face cache.
2. Replace `python3` in `command` with the interpreter of an environment that has `torch` and `transformers`, or vLLM. `{root}` becomes the path of this repository.
3. Write the callable's `config` to a file as JSON, with `{root}` and `{assets}` filled in: `framework/tools/settings CONFIG | jq '.callable[0].config'` prints it. Then run [check](check/README.md) on it. This tests the callable without the worker.
4. Expect the vLLM one to need `--allow`, since `bfloat16` answers can change with the batch. [What that costs you](../framework/vendor/CALLABLE.md#what-the-answers-depend-on) is a decision to make before serving.
