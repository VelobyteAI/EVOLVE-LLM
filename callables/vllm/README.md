# vLLM

**[model.py](model.py) has been verified on vLLM 0.34.0 (`Qwen/Qwen3-0.6B`, `bfloat16`, RTX 3080 Ti, `gpu_memory_utilization: 0.28`, ~3.26 GiB VRAM).** It uses internal interfaces, which change between versions. Run the [checker](../check/README.md) on your node before you serve with it. On `Qwen3-0.6B` `bfloat16` (`5` sequences of `64` tokens, `--allow 50`), all 13 checks passed (`forks` 0/400, `draws` 0/208, `wants` 0/106, `answered` 0/520, `form` 0/1824, `close` 0/2; `bfloat16` rounding diffs `0.9%–3.1%` across `chunks`/`rollback`/`reuse`/`idle`/`modes`/`batches`).

```json
{"command": ["python3", "callables/process/serve.py", "callables/vllm/model.py"], "model": "deepseek-ai/DeepSeek-V3", "dtype": "auto", "budget": 8192, "engine": {"tensor_parallel_size": 8}}
```

`engine` holds any other field of vLLM's `EngineArgs`. `budget` is the most tokens in one forward pass.

For workers that verify `K` drafted guesses per step (for example `K = 4`), pass `speculative_config` and a prefill/mixed graph ceiling in `engine` so uniform `1 + K`-token verification batches hit `FULL` CUDA graphs (and medium prefills or mixed batches stay on piecewise graphs rather than falling back to eager mode):

```json
"engine": {
  "compilation_config": {"max_prefill_cudagraph_capture_tokens": 128},
  "speculative_config": {"method": "ngram", "num_speculative_tokens": 4, "prompt_lookup_min": 1, "prompt_lookup_max": 1}
}
```

Leave `speculative_config` unset for undrafted workers so `1`-token decode keeps `FULL` CUDA graphs (a static `num_speculative_tokens > 0` captures `FULL` decode graphs only for `1 + K` tokens).

## How it runs

It builds vLLM's `EngineCore`, which loads the model, sizes the cache and compiles, and then never uses its scheduler. Each sequence owns a fixed range of cache blocks, so a kept history stays resident without vLLM's prefix cache, and a fork uses vLLM's own block copies. Sequences whose history matches or rolls back within their resident tokens stay in vLLM's worker state and update incrementally via `CachedRequestData` and staged token writes; fresh starts, fork targets and diverged histories recreate their `NewRequestData`.

A function sent to the workers runs the forward pass and takes the hidden states before vLLM samples. When `num_speculative_tokens` covers a row's extra answers (`1 < want <= len(tokens)`), `forward` passes those trailing tokens in `scheduled_spec_decode_tokens` so vLLM treats uniform extensions as decode-graph eligible and computes `batch.logits_indices` on the GPU. Otherwise, if any row wants more positions than vLLM selected, the function selects the wanted positions from the same hidden states.

| Mode | vLLM's choice |
| --- | --- |
| 0 | Its own dispatch: a captured whole graph or captured pieces where one fits the shape, and launches from the host otherwise |
| 1 | Launches from the host for every step, with no captured graph |

`cudagraph_mode` in `engine.compilation_config` decides what is captured. If it is `NONE`, only one mode is offered.

It refuses to open with a model that has more than one kind of cache or a window, with pipeline or data parallelism, with the older model runner, or with too few blocks for all sequences at full length. Lower the limits, or raise `gpu_memory_utilization` in `engine`.

## What to expect

Resident sequences update only their new tokens rather than resending the whole history on every step, and drafted verification batches hit captured graphs (piecewise by default, or `FULL` when `drafts` matches the worker's guess count). Batches change the arithmetic, as they do in vLLM itself.

## SGLang

There is no SGLang callable. To write one, provide `open` and `forward` as [process](../process/README.md) describes. Inside, build SGLang's model runner without its scheduler and give each sequence a fixed range of token slots in its memory pool. For every call, build a forward batch whose tokens, positions and slots cover the new tokens of each row, run it, and take the logits at all positions rather than the last. For `moves`, copy the slots. The radix cache is not needed, since the worker decides what stays resident. None of this has been checked against SGLang's source.
