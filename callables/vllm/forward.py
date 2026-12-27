import atexit
from array import array
from itertools import accumulate, cycle

from vllm.engine.arg_utils import EngineArgs
from vllm.sampling_params import SamplingParams
from vllm.utils.torch_utils import async_tensor_h2d
from vllm.v1.core.kv_cache_utils import KVCacheBlockCopy
from vllm.v1.core.sched.output import CachedRequestData, NewRequestData, SchedulerOutput
from vllm.v1.core.single_type_kv_cache_manager import FullAttentionManager
from vllm.v1.engine.core import EngineCore
from vllm.v1.executor.abstract import Executor

LATER = [-1]
CALLS = 2
PART = 1024


def feed(states, grown):
    for name, start, tokens in grown:
        index, end = states.req_id_to_index[name], start + len(tokens)
        if tokens == LATER:
            end = start
        elif (shared := getattr(states.all_token_ids, "_uva_buf", None)) is not None:
            shared.np[index, start:end] = tokens
        else:
            states.all_token_ids.stage_write(index, start, tokens)
        states.prefill_len.np[index] = end
        states.num_computed_tokens.stage_write_elem(index, start)


def copied(runner, pairs):
    import torch

    seen, whole = set(), runner.kv_cache_config.num_blocks
    for cache in runner.kv_caches:
        if cache.data_ptr() not in seen:
            seen.add(cache.data_ptr())
            source, target = torch.tensor(pairs, device=cache.device).T
            blocks = cache.unflatten(0, (whole, -1))
            blocks[target] = blocks[source]


def launch(worker, output, grown, wants, vocabulary, plain, call, crossing):
    import torch

    runner = worker.model_runner
    states = runner.req_states
    for staged in (states.all_token_ids, states.total_len, states.num_computed_tokens, *runner.block_tables.block_tables):
        staged.clear_staged_writes()
    with torch.inference_mode():
        if crossing:
            copied(runner, crossing)
        feed(states, grown)
        if grown and not output.scheduled_new_reqs:
            states.apply_staged_writes()
        runner.execute_model(output, is_profile=plain)
        state, runner.execute_model_state = runner.execute_model_state, None
        batch = state.input_batch
        device = batch.idx_mapping.device
        reads = [max(1, wants[name]) for name in batch.req_ids]
        ends = list(accumulate(reads))
        places = slice(output.total_num_scheduled_tokens)
        if ends[-1] != output.total_num_scheduled_tokens:
            places = torch.cat([torch.arange(end - n, end) for end, n in zip(batch.query_start_loc_np[1:].tolist(), reads)]).to(device)
        best = []
        for part in state.hidden_states[places].split(PART):
            logits = runner.model.compute_logits(part)
            if logits.shape[-1] != vocabulary:
                raise ValueError(f"the model has {logits.shape[-1]} tokens and the worker expects {vocabulary}")
            best.append(logits.max(-1))
        value, index = (torch.cat(parts) for parts in zip(*best))
        states.last_sampled_tokens[batch.idx_mapping, 0] = index[async_tensor_h2d([end - 1 for end in ends], device=device)]
        copy, done = torch.where(value.isfinite(), index, -1).to("cpu", non_blocking=True), torch.cuda.Event()
        done.record()
    worker.launched = {**getattr(worker, "launched", {}), call: (done, copy, {name: slice(end - n, end) for name, n, end in zip(batch.req_ids, reads, ends)})}


def look(worker, call):
    done, copy, spans = worker.launched[call]
    if done.query():
        chosen = copy.tolist()
        return {name: chosen[span] for name, span in spans.items()}


def started(config, limits, budget):
    count, length, _ = limits
    ours = dict(model=config["model"], dtype=config["dtype"], max_model_len=length, max_num_seqs=count,
                max_num_batched_tokens=budget, enable_prefix_caching=False, async_scheduling=False)
    settings = EngineArgs(**config.get("engine", {}) | ours).create_engine_config()
    parallel = settings.parallel_config
    if parallel.world_size_across_dp != parallel.tensor_parallel_size:
        raise ValueError("this callable needs tensor parallelism only")
    engine = EngineCore(settings, Executor.get_class(settings), collect_stats=False)
    atexit.register(engine.shutdown)
    cache = engine.scheduler.kv_cache_config
    groups = cache.kv_cache_groups
    if len(groups) != 1 or groups[0].manager_cls is not FullAttentionManager:
        raise ValueError("this callable needs a model with one kind of full attention")
    return engine.model_executor.collective_rpc, settings.compilation_config, cache.num_blocks, groups[0].block_size


def open(config, limits, budget):
    count, length, vocabulary = limits
    ask, compiled, room, size = started(config, limits, budget)
    each = -(-length // size)
    if room <= count * each:
        raise ValueError(f"the cache has {room} blocks and {count * each + 1} are needed")
    greedy = SamplingParams(temperature=0.0, max_tokens=1)
    calls, named, resident = cycle(range(CALLS)), set(), {}

    def blocks(sequence, tokens):
        first = 1 + sequence * each
        return list(range(first, first - (-tokens // size)))

    def begun(sequence, history, tokens):
        text = history + tokens
        return NewRequestData(req_id=str(sequence), packed_block_ids=(array("i", blocks(sequence, len(text))),), mm_features=[], sampling_params=greedy,
                              pooling_params=None, lora_request=None, prompt_token_ids=text, prefill_token_ids=text,
                              num_computed_tokens=len(history))

    def forward(mode, moves, rows):
        nonlocal named, resident
        kept = {name: held for name, held in resident.items() if name not in {str(target) for _, target, _ in moves}}
        resident, output, grown, more, sizes = {}, SchedulerOutput.make_empty(), [], [], {}
        for sequence, history, tokens, *_ in rows:
            name, own = str(sequence), blocks(sequence, len(history) + len(tokens))
            held = kept.pop(name, 0) if history else 0
            if held:
                grown.append((name, len(history), tokens))
                more.append((own[held:],) if len(own) > held else None)
            elif tokens == LATER:
                raise RuntimeError("the text before a token still to come is not there any more")
            else:
                output.scheduled_new_reqs.append(begun(sequence, history, tokens))
            sizes[name] = max(held, len(own))
        kept.update(sizes)
        output.finished_req_ids = named - (set(kept) - {request.req_id for request in output.scheduled_new_reqs})
        if grown:
            output.scheduled_cached_reqs = CachedRequestData([name for name, *_ in grown], [], more, [start for _, start, _ in grown], [0] * len(grown))
        output.num_scheduled_tokens = {str(sequence): len(tokens) for sequence, _, tokens, *_ in rows}
        output.total_num_scheduled_tokens = sum(output.num_scheduled_tokens.values())
        pairs = [pair for source, target, keep in moves if source != target for pair in zip(blocks(source, keep), blocks(target, keep))]
        crossing = pairs if {source for source, *_ in moves} & {target for _, target, _ in moves} else []
        output.kv_cache_block_copies = [] if crossing else [KVCacheBlockCopy(*pair) for pair in pairs]
        named, call, wants = set(kept), next(calls), {str(sequence): want for sequence, _, _, want, _ in rows}
        ask(launch, args=(output, grown, wants, vocabulary, bool(mode), call, crossing))
        resident = kept

        def read():
            chosen = next(filter(None, ask(look, args=(call,))), None)
            return chosen and [None if -1 in chosen[name] else chosen[name][:want] for name, want in wants.items()]

        return read

    longest = max(compiled.prefill_cudagraph_capture_token_sizes or [0]) or compiled.max_cudagraph_capture_size or 0
    for rows, tokens in ((1, budget), (min(2, count), min(budget // 2, longest // 2 + 1))):
        warm = forward(0, [], [(sequence, [], [0] * min(length, tokens), 1, []) for sequence in range(rows)])
        while (answers := warm()) is None:
            pass
        if None in answers:
            raise ValueError("the model has no finite answer")
    return forward, 2 if compiled.cudagraph_mode else 1
