# Callables

Each folder supplies a computation through [the interface](../framework/vendor/CALLABLE.md). The worker knows only the library and the configuration it is given.

| Folder | What it hides |
| --- | --- |
| [process](process/README.md) | How a call reaches a computation in another process |
| [torch](torch/README.md) | How a Hugging Face model runs |
| [vllm](vllm/README.md) | How vLLM's engine runs a model, and what SGLang would need |
| [ngram](ngram/README.md) | A drafter without a model |
| [check](check/README.md) | How any of these is tested |

`callables/build DIRECTORY` writes `process.so`, `ngram.so` and `check` there. It needs a C11 and a C++20 compiler and glibc 2.34 or later.

To add your own, export the three functions from a shared library, or write a Python file for [process](process/README.md). Then run the checker on it with the limits you mean to serve.
