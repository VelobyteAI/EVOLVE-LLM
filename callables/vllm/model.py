import atexit
from itertools import accumulate, cycle

from vllm.engine.arg_utils import EngineArgs
from vllm.sampling_params import SamplingParams
from vllm.utils.torch_utils import async_tensor_h2d
from vllm.v1.core.kv_cache_utils import KVCacheBlockCopy
from vllm.v1.core.sched.output import CachedRequestData, NewRequestData, SchedulerOutput
from vllm.v1.engine.core import EngineCore
from vllm.v1.executor.abstract import Executor
from vllm.v1.kv_cache_interface import is_full_attention_spec


def launch(worker, output, updates, wants, vocabulary, plain, turn):
    import torch

    runner = worker.model_runner
    states = runner.req_states
    for staged in (states.all_token_ids, states.total_len, states.num_computed_tokens, *runner.block_tables.block_tables):
        staged.clear_staged_writes()
    with torch.inference_mode():
        for name, start, tokens in updates:
            index, end = states.req_id_to_index[name], start + len(tokens)
            if tokens == [-1]:
                states.prefill_len.np[index] = start
            else:
                states.all_token_ids.stage_write(index, start, tokens)
                states.prefill_len.np[index] = end
            states.total_len.stage_write_elem(index, end)
            states.num_computed_tokens.stage_write_elem(index, start)
        if updates and not output.scheduled_new_reqs:
            states.apply_staged_writes()
        runner.execute_model(output, is_profile=plain)
        state, runner.execute_model_state = runner.execute_model_state, None
        batch = state.input_batch
        reads = [max(1, wants[name]) for name in batch.req_ids]
        ends = list(accumulate(reads))
        hidden = state.hidden_states[: output.total_num_scheduled_tokens]
        if ends[-1] != output.total_num_scheduled_tokens:
            places, spec = batch.logits_indices, output.scheduled_spec_decode_tokens
            if len(places) != ends[-1] or any(r > 1 and len(spec.get(n, ())) != r - 1 for n, r in zip(batch.req_ids, reads)):
                places = torch.cat([torch.arange(end - n, end) for end, n in zip(batch.query_start_loc_np[1:].tolist(), reads)]).to(places.device)
            hidden = state.hidden_states[places]
        parts = []
        for part in hidden.split(1024):
            logits = runner.model.compute_logits(part)
            if logits.shape[-1] != vocabulary:
                raise ValueError(f"the model has {logits.shape[-1]} tokens and the worker expects {vocabulary}")
            parts.append(logits.max(-1))
        finite, index = torch.cat([value.isfinite() for value, _ in parts]), torch.cat([index for _, index in parts])
        last = index if len(index) == len(ends) else index[async_tensor_h2d([end - 1 for end in ends], device=index.device)]
        states.last_sampled_tokens[batch.idx_mapping, 0] = last
        copy, done = torch.where(finite, index, -1).to("cpu", non_blocking=True), torch.cuda.Event()
        done.record()
    spans = {name: slice(end - n, end) for name, n, end in zip(batch.req_ids, reads, ends)}
    worker.launched = {**getattr(worker, "launched", {}), turn: (done, copy, spans, wants)}


def look(worker, turn):
    done, copy, spans, wants = worker.launched[turn]
    if done.query():
        chosen = copy.tolist()
        return {name: None if -1 in chosen[span] else chosen[span][: wants[name]] for name, span in spans.items()}


def open(config, limits, budget):
    count, length, vocabulary = limits
    ours = dict(model=config["model"], dtype=config["dtype"], max_model_len=length, max_num_seqs=count,
                max_num_batched_tokens=budget, enable_prefix_caching=False, async_scheduling=False)
    settings = EngineArgs(**config.get("engine", {}) | ours).create_engine_config()
    if not getattr(settings, "use_v2_model_runner", True) or settings.parallel_config.world_size_across_dp != settings.parallel_config.tensor_parallel_size:
        raise ValueError("this callable needs model runner V2 and tensor parallelism only")
    engine = EngineCore(settings, Executor.get_class(settings), log_stats=False)
    atexit.register(engine.shutdown)
    cache = engine.scheduler.kv_cache_config
    specs = [group.kv_cache_spec for group in cache.kv_cache_groups]
    if len(specs) != 1 or not is_full_attention_spec(specs[0]):
        raise ValueError("this callable needs a model with one kind of full attention")
    size, sampling = specs[0].block_size, SamplingParams(temperature=0.0, max_tokens=1)
    each, spec_limit, resident, turns = -(-length // size), settings.num_speculative_tokens, {}, cycle(range(2))
    if cache.num_blocks <= count * each:
        raise ValueError(f"the cache has {cache.num_blocks} blocks and {count * each + 1} are needed")

    def blocks(sequence, tokens):
        return range(1 + sequence * each, 1 + sequence * each - (-tokens // size))

    def request(sequence, history, tokens):
        whole = history + tokens
        return NewRequestData(req_id=str(sequence), block_ids=(list(blocks(sequence, len(whole))),), mm_features=[],
                              sampling_params=sampling, pooling_params=None, lora_request=None,
                              prompt_token_ids=whole, prefill_token_ids=whole, num_computed_tokens=len(history))

    def forward(mode, moves, rows):
        copied, needs, turn = {target for _, target, _ in moves}, {}, next(turns)
        finished, new_reqs, cached, updates, spec = {str(s) for s in copied if s in resident}, [], [], [], {}
        for sequence, history, tokens, want in rows:
            name, start, end = str(sequence), len(history), len(history) + len(tokens)
            need, held = -(-end // size), resident.get(sequence, 0)
            if held and start and sequence not in copied:
                cached.append((name, (list(blocks(sequence, end)[held:]),) if need > held else None, start, 0))
                updates.append((name, start, tokens))
                need = max(held, need)
            else:
                sequence in resident and finished.add(name)
                new_reqs.append(request(sequence, history, tokens))
            needs[sequence] = need
            if spec_limit and 1 < want <= len(tokens) and want - 1 <= spec_limit:
                spec[name] = tokens[-(want - 1) :]
        output = SchedulerOutput.make_empty()
        output.finished_req_ids, output.scheduled_new_reqs, output.scheduled_spec_decode_tokens = finished, new_reqs, spec
        if cached:
            ids, new_blocks, computed, outs = map(list, zip(*cached))
            output.scheduled_cached_reqs = CachedRequestData(ids, [], new_blocks, computed, outs)
        output.num_scheduled_tokens = {str(sequence): len(tokens) for sequence, _, tokens, _ in rows}
        output.total_num_scheduled_tokens, output.num_common_prefix_blocks = sum(output.num_scheduled_tokens.values()), [0]
        output.kv_cache_block_copies = [KVCacheBlockCopy(*p) for s, t, k in moves for p in zip(blocks(s, k), blocks(t, k))]
        needs = {**resident, **needs}
        resident.clear()
        engine.model_executor.collective_rpc(launch, args=(output, updates, {str(r[0]): r[3] for r in rows}, vocabulary, bool(mode), turn))
        resident.update(needs)
        names = list(output.num_scheduled_tokens)

        def read():
            answers = next(filter(None, engine.model_executor.collective_rpc(look, args=(turn,))), None)
            return answers and [answers[name] for name in names]

        return read

    first = forward(0, [], [(0, [], [0] * min(length, budget), 1)])
    while (answers := first()) is None:
        pass
    if answers == [None]:
        raise ValueError("the model has no finite answer")
    return forward, 2 if settings.compilation_config.cudagraph_mode else 1
