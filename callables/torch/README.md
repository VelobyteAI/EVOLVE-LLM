# Hugging Face models

[model.py](model.py) serves a causal language model from `transformers`. Run it through [process](../process/README.md).

| Setting | Meaning |
| --- | --- |
| `model` | A directory or a name in the local cache |
| `revision` | The commit to load, `main` by default |
| `dtype` | Such as `float32` or `bfloat16` |
| `device` | Such as `cpu`, `cuda:0` or `auto` |
| `threads` | CPU threads, optional |
| `places` | How many texts to keep in host memory beside the sequences, 0 by default. Each takes as much as its tokens need: for Qwen3-0.6B in `float32`, about 230 KB a token. |
| `cache` | `false` recomputes the whole history on every call, for models that the cache cannot serve |

The vocabulary limit must equal the width of the model's logits. For Qwen3-0.6B that is 151936, which is more than its tokenizer has.

## How it runs

Every sequence has a fixed row in one tensor per layer, and a token's place in the row is its position. Forgetting tokens therefore needs no work, a fork copies the front of a row, and a mask keeps each token from seeing later places. Memory is reserved for all sequences at their full length when it opens, so an opening that succeeds has the room it needs.

Mode 0 runs entries together, grouped so that padding stays within the budget. Mode 1 runs each entry alone. It is slower, and shows whether batching changed an answer.

The cache refuses models with a sliding window or a mixture of attention kinds, and models that keep other state fail to open. With `cache` false any causal model should work, slowly.

The language-model head runs only at the positions whose answers are wanted, through the `logits_to_keep` mask of `transformers` 5.22. A model or version that does not honour the mask fails to open.

A row fails if the greatest logit at a wanted position is not finite, and its stored state is cleared.

With `places`, the callable offers one store that ends with the process. Its name is the number of the process that started this one, because no other callable can use it. The state of a text is copied to host memory and back, and the engine decides which texts are worth it. With `cache` false there is no store.

A store pays only when computing a prompt again costs more than copying its state. That is more likely with a large model and long prompts. A small model on a fast card gets slower by it: reading the prompt again is cheap there, and every call waits while a text is copied. So compare your own requests with and without `places` before you keep it.

## Floating point

The shape of a call changes how sums are rounded, both when entries run together and when one entry arrives in different pieces. Measured on a CPU with Qwen3-0.6B, comparing eight random sequences run together and alone, over 1073 positions:

| `dtype` | Largest change in a logit | Changed choices |
| --- | --- | --- |
| `float32` | 0.00005 | 0 |
| `bfloat16` | 0.56 | 8 |

Every changed `bfloat16` choice was between two logits at most 0.0625 apart. The [checker](../check/README.md) passes with `float32` and fails with `bfloat16`, where 1 to 2 % of choices also changed when the same tokens came in one call rather than one at a time. Mode 1 does not prevent that. Such answers break the interface's rule that they depend on the history alone. Use `float32` where that rule matters. CUDA has not been measured.
