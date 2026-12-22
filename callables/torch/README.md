# Hugging Face models

[model.py](model.py) serves a causal language model from `transformers`. Run it through [process](../process/README.md).

| Setting | Meaning |
| --- | --- |
| `model` | A directory or a name in the local cache |
| `dtype` | Such as `float32` or `bfloat16` |
| `device` | Such as `cpu`, `cuda:0` or `auto` |
| `threads` | CPU threads, optional |
| `cache` | `false` recomputes the whole history on every call, for models that the cache cannot serve |

The vocabulary limit must equal the width of the model's logits. For Qwen3-0.6B that is 151936, which is more than its tokenizer has.

## How it runs

Every sequence has a fixed row in one tensor per layer, and a token's place in the row is its position. Forgetting tokens therefore needs no work, a fork copies the front of a row, and a mask keeps each token from seeing later places. Memory is reserved for all sequences at their full length when it opens, so an opening that succeeds has the room it needs.

Mode 0 runs entries together, grouped so that padding stays within the budget. Mode 1 runs each entry alone. It is slower, and shows whether batching changed an answer.

The cache refuses models with a sliding window or a mixture of attention kinds, and models that keep other state fail to open. With `cache` false any causal model should work, slowly.

A row whose greatest logit is not finite fails, and its stored state is cleared.

## Floating point

Batching changes the shapes of the tensors, so sums are rounded differently. Measured on a CPU with Qwen3-0.6B, comparing eight random sequences run together and alone, over 1073 positions:

| `dtype` | Largest change in a logit | Changed choices |
| --- | --- | --- |
| `float32` | 0.00005 | 0 |
| `bfloat16` | 0.56 | 8 |

Every changed `bfloat16` choice was between two logits at most 0.0625 apart. The answers do then depend on the batch, which the interface forbids and no check here can repair. Use `float32`, or accept the difference knowingly. CUDA has not been measured.
