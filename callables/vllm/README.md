# vLLM

**[model.py](model.py) has never been run.** vLLM was not installed where it was written. It was written against the source of vLLM at commit `da227e4460d0b0b1c60692e22c7f301915741a4d` (21 October 2026), and only the names and arguments it uses were compared with that source. It uses internal interfaces, which change between versions. Run the [checker](../check/README.md) on your node before you serve with it.

```json
{"command": ["python3", "callables/process/serve.py", "callables/vllm/model.py"], "model": "deepseek-ai/DeepSeek-V3", "dtype": "auto", "budget": 8192, "engine": {"tensor_parallel_size": 8}}
```

`engine` holds any other field of vLLM's `EngineArgs`. `budget` is the most tokens in one forward pass.

## How it runs

It builds vLLM's `EngineCore`, which loads the model, sizes the cache and compiles, and then never uses its scheduler. Every step hands the executor a `SchedulerOutput` in which each entry is a new request whose first `keep` tokens are already computed. Each sequence owns a fixed range of cache blocks, so a kept history stays resident without vLLM's prefix cache, and a fork uses vLLM's own block copies.

A function sent to the workers runs the forward pass and takes the hidden states before vLLM samples. If every entry wants only its last answer, it computes logits at the positions vLLM itself chose for sampling, one per request. vLLM gives more than one only for tokens it drafted itself, so otherwise the function selects the wanted positions from the same hidden states.

| Mode | vLLM's choice |
| --- | --- |
| 0 | Its own dispatch: a captured whole graph or captured pieces where one fits the shape, and launches from the host otherwise |
| 1 | Launches from the host for every step, with no captured graph |

`cudagraph_mode` in `engine.compilation_config` decides what is captured. If it is `NONE`, only one mode is offered.

It refuses to open with a model that has more than one kind of cache or a window, with pipeline or data parallelism, with the older model runner, or with too few blocks for all sequences at full length. Lower the limits, or raise `gpu_memory_utilization` in `engine`.

## What to expect

Sending the whole history with every entry costs time on the host that grows with its length. vLLM's scheduler avoids that with incremental requests. Batches change the arithmetic, as they do in vLLM itself.

## SGLang

There is no SGLang callable. To write one, provide `open` and `forward` as [process](../process/README.md) describes. Inside, build SGLang's model runner without its scheduler and give each sequence a fixed range of token slots in its memory pool. For every call, build a forward batch whose tokens, positions and slots cover the new tokens of each row, run it, and take the logits at all positions rather than the last. For `moves`, copy the slots. The radix cache is not needed, since the worker decides what stays resident. None of this has been checked against SGLang's source.
