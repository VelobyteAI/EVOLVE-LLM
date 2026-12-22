import atexit
from itertools import accumulate

from vllm.engine.arg_utils import EngineArgs
from vllm.sampling_params import SamplingParams
from vllm.v1.core.kv_cache_utils import KVCacheBlockCopy
from vllm.v1.core.sched.output import NewRequestData, SchedulerOutput
from vllm.v1.engine.core import EngineCore
from vllm.v1.executor.abstract import Executor
from vllm.v1.kv_cache_interface import is_full_attention_spec


def choose(worker, output, wants, vocabulary, launched):
    import torch

    runner, finite, chosen = worker.model_runner, [], []
    with torch.inference_mode():
        runner.execute_model(output, is_profile=launched)
        state, runner.execute_model_state = runner.execute_model_state, None
        batch = state.input_batch
        reads = [max(1, wants[name]) for name in batch.req_ids]
        places = batch.logits_indices
        if max(reads) > 1:
            ends = batch.query_start_loc_np[1:].tolist()
            places = torch.cat([torch.arange(end - n, end) for end, n in zip(ends, reads)]).to(places.device)
        for part in state.hidden_states[places].split(1024):
            logits = runner.model.compute_logits(part)
            if logits is None:
                continue
            if logits.shape[-1] != vocabulary:
                raise ValueError(f"the model has {logits.shape[-1]} tokens and the worker expects {vocabulary}")
            value, index = logits.max(-1)
            finite += value.isfinite().tolist()
            chosen += index.tolist()
    spans = {name: slice(end - n, end) for name, n, end in zip(batch.req_ids, reads, accumulate(reads))}
    return chosen and {name: chosen[span][: wants[name]] if all(finite[span]) else None for name, span in spans.items()}


def open(config, limits, budget):
    count, length, vocabulary = limits
    ours = dict(model=config["model"], dtype=config["dtype"], max_model_len=length, max_num_seqs=count)
    ours |= dict(max_num_batched_tokens=budget, enable_prefix_caching=False, async_scheduling=False)
    settings = EngineArgs(**config.get("engine", {}) | ours).create_engine_config()
    parallel = settings.parallel_config
    if not getattr(settings, "use_v2_model_runner", True) or parallel.world_size_across_dp != parallel.tensor_parallel_size:
        raise ValueError("this callable needs model runner V2 and tensor parallelism only")
    engine = EngineCore(settings, Executor.get_class(settings), log_stats=False)
    atexit.register(engine.shutdown)
    cache = engine.scheduler.kv_cache_config
    specs = [group.kv_cache_spec for group in cache.kv_cache_groups]
    if len(specs) != 1 or not is_full_attention_spec(specs[0]):
        raise ValueError("this callable needs a model with one kind of full attention")
    size = specs[0].block_size
    each = -(-length // size)
    if cache.num_blocks <= count * each:
        raise ValueError(f"the cache has {cache.num_blocks} blocks and {count * each + 1} are needed")
    sampling = SamplingParams(temperature=0.0, max_tokens=1)
    previous = set()

    def blocks(sequence, tokens):
        first = 1 + sequence * each
        return list(range(first, first - (-tokens // size)))

    def request(sequence, history, tokens):
        whole = history + tokens
        fixed = dict(mm_features=[], sampling_params=sampling, pooling_params=None, lora_request=None)
        fixed |= dict(prompt_token_ids=whole, prefill_token_ids=whole, num_computed_tokens=len(history))
        return NewRequestData(req_id=str(sequence), block_ids=(blocks(sequence, len(whole)),), **fixed)

    def forward(mode, moves, rows):
        nonlocal previous
        output = SchedulerOutput.make_empty()
        output.finished_req_ids = previous
        output.scheduled_new_reqs = [request(*row[:3]) for row in rows]
        output.num_scheduled_tokens = {str(sequence): len(tokens) for sequence, _, tokens, _ in rows}
        output.total_num_scheduled_tokens = sum(output.num_scheduled_tokens.values())
        output.num_common_prefix_blocks = [0]
        pairs = [zip(blocks(source, keep), blocks(target, keep)) for source, target, keep in moves]
        output.kv_cache_block_copies = [KVCacheBlockCopy(*pair) for run in pairs for pair in run]
        previous = set(output.num_scheduled_tokens)
        wants = {str(row[0]): row[3] for row in rows}
        replies = engine.model_executor.collective_rpc(choose, args=(output, wants, vocabulary, bool(mode)))
        answers = next(filter(None, replies))
        return [answers[str(row[0])] for row in rows]

    if forward(0, [], [(0, [], [0], 1)]) == [None]:
        raise ValueError("the model has no finite answer")
    return forward, 2 if settings.compilation_config.cudagraph_mode else 1
