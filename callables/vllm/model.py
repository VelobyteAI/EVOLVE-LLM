import atexit
import os
from contextlib import suppress
from itertools import accumulate, cycle

from vllm.engine.arg_utils import EngineArgs
from vllm.sampling_params import SamplingParams
from vllm.utils.torch_utils import async_tensor_h2d
from vllm.v1.core.kv_cache_utils import KVCacheBlockCopy
from vllm.v1.core.sched.output import CachedRequestData, NewRequestData, SchedulerOutput
from vllm.v1.engine.core import EngineCore
from vllm.v1.executor.abstract import Executor
from vllm.v1.kv_cache_interface import is_full_attention_spec


MENU = dict.fromkeys(("temperature", "top_p", "top_k", "min_p", "seed"), {"form": "number", "state": "same"})


def sampling(words, vocabulary):
    given, names = {}, list(MENU)
    while words:
        place, size = words[:2]
        with suppress(ValueError):
            value = float(bytes(words[2 : 2 + size]))
            if value == value:
                given[names[place]] = value
        words = words[2 + size :]

    def within(name, usual, low, high):
        return min(max(given.get(name, usual), low), high)

    return SamplingParams(temperature=within("temperature", 0, 0, 2), top_p=within("top_p", 1, 1e-6, 1), min_p=within("min_p", 0, 0, 1),
                          top_k=int(within("top_k", 0, -1, vocabulary)), seed=int(within("seed", 0, -(2**53), 2**53)), max_tokens=1)


def gated(worker, rows):
    from gate import Gate

    worker.gate = Gate(rows)


def freed(worker):
    return worker.gate.freed()


def release(worker, fills):
    gate, states = worker.gate, worker.model_runner.req_states
    good = fills is not None and gate.fresh()
    if good:
        starts, picks, places = worker.prepared
        for name, start, tokens in fills:
            place, (row, first) = states.req_id_to_index[name], places[name]
            states.all_token_ids._uva_buf.np[place, start : start + len(tokens)] = tokens
            starts[row] = start
            picks[first[0]] = first[1] + len(tokens) - 1
        good = gate.fresh()
    gate.go()
    return good


def launch(worker, output, updates, changes, wants, vocabulary, plain, turn, early=False):
    import torch

    runner = worker.model_runner
    states = runner.req_states
    for staged in (states.all_token_ids, states.total_len, states.num_computed_tokens, *runner.block_tables.block_tables):
        staged.clear_staged_writes()
    with torch.inference_mode():
        if early:
            worker.gate.arm()
        for name, start, tokens in updates:
            index, end = states.req_id_to_index[name], start + len(tokens)
            if early:
                states.prefill_len.np[index] = states.max_model_len
            elif tokens == [-1]:
                states.prefill_len.np[index] = start
            else:
                if shared := getattr(states.all_token_ids, "_uva_buf", None):
                    shared.np[index, start:end] = tokens
                else:
                    states.all_token_ids.stage_write(index, start, tokens)
                states.prefill_len.np[index] = end
            states.num_computed_tokens.stage_write_elem(index, start)
        if updates and not output.scheduled_new_reqs:
            states.apply_staged_writes()
        if early:
            pool = states.num_computed_tokens.write_contents
            starts = pool._uva_bufs[pool._curr].np
        for name, params in changes.items():
            runner.sampler.add_request(states.req_id_to_index[name], params)
        if changes and not output.scheduled_new_reqs:
            runner.sampler.apply_staged_writes()
        runner.execute_model(output, is_profile=plain)
        state, runner.execute_model_state = runner.execute_model_state, None
        batch = state.input_batch
        reads = [max(1, wants[name]) for name in batch.req_ids]
        ends = list(accumulate(reads))
        places = slice(output.total_num_scheduled_tokens)
        if ends[-1] != output.total_num_scheduled_tokens:
            places, spec = batch.logits_indices, output.scheduled_spec_decode_tokens
            if len(places) != ends[-1] or any(r > 1 and len(spec.get(n, ())) != r - 1 for n, r in zip(batch.req_ids, reads)):
                places = torch.cat([torch.arange(end - n, end) for end, n in zip(batch.query_start_loc_np[1:].tolist(), reads)]).to(places.device)
        rows = batch.idx_mapping.repeat_interleave(async_tensor_h2d(reads, device=batch.idx_mapping.device), output_size=ends[-1])
        warm = runner.sampler.sampling_states.temperature
        parts = []
        for part, row, spot in zip(*(whole.split(1024) for whole in (state.hidden_states[places], rows, batch.positions[places]))):
            logits = runner.model.compute_logits(part)
            if logits.shape[-1] != vocabulary:
                raise ValueError(f"the model has {logits.shape[-1]} tokens and the worker expects {vocabulary}")
            value, index = logits.max(-1)
            if warm.np[batch.idx_mapping_np].any():
                drawn, _ = runner.sampler.sample(logits, row, batch.idx_mapping, batch.idx_mapping_np, spot, None, None, None)
                index = torch.where((warm.gpu[row] == 0) | ~value.isfinite(), index, drawn)
            parts.append((value, index))
        finite, index = torch.cat([value.isfinite() for value, _ in parts]), torch.cat([index for _, index in parts])
        if early:
            picks = next(worker.gate.picks)
            picks.np[: len(ends)] = [end - 1 for end in ends]
            order = {name: row for row, (name, *_) in enumerate(updates)}
            worker.prepared = starts, picks.np, {name: (order[name], (at, end - n)) for at, (name, n, end) in enumerate(zip(batch.req_ids, reads, ends))}
        last = index[picks.uva(len(ends))] if early else index if len(index) == len(ends) else index[async_tensor_h2d([end - 1 for end in ends], device=index.device)]
        states.last_sampled_tokens[batch.idx_mapping, 0] = last
        copy, done = torch.where(finite, index, -1).to("cpu", non_blocking=True), torch.cuda.Event()
        done.record()
    spans = {name: slice(end - n, end) for name, n, end in zip(batch.req_ids, reads, ends)}
    worker.launched = {**getattr(worker, "launched", {}), turn: (done, copy, spans)}


def look(worker, turn):
    done, copy, spans = worker.launched[turn]
    if done.query():
        chosen = copy.tolist()
        return {name: chosen[span] for name, span in spans.items()}


def open(config, limits, budget):
    count, length, vocabulary = limits
    ours = dict(model=config["model"], dtype=config["dtype"], max_model_len=length, max_num_seqs=count,
                max_num_batched_tokens=budget, enable_prefix_caching=False, async_scheduling=False)
    settings = EngineArgs(**config.get("engine", {}) | ours).create_engine_config()
    if not getattr(settings, "use_v2_model_runner", True) or settings.parallel_config.world_size_across_dp != settings.parallel_config.tensor_parallel_size:
        raise ValueError("this callable needs model runner V2 and tensor parallelism only")
    early = config.get("early_room", 0)
    if early:
        if settings.parallel_config.world_size > 1 or settings.num_speculative_tokens or config.get("share") or config.get("places"):
            raise ValueError("early_room works with one card, without speculative_config, share and places")
        from gate import widen

        os.environ["CUDA_MODULE_LOADING"] = "EAGER"
        widen()
    engine = EngineCore(settings, Executor.get_class(settings), log_stats=False)
    atexit.register(engine.shutdown)
    cache = engine.scheduler.kv_cache_config
    specs = [group.kv_cache_spec for group in cache.kv_cache_groups]
    if len(specs) != 1 or not is_full_attention_spec(specs[0]):
        raise ValueError("this callable needs a model with one kind of full attention")
    size = specs[0].block_size
    each, spec_limit, resident, turns = -(-length // size), settings.num_speculative_tokens, {}, cycle(range(4))
    if cache.num_blocks <= count * each:
        raise ValueError(f"the cache has {cache.num_blocks} blocks and {count * each + 1} are needed")

    def blocks(sequence, tokens):
        return range(1 + sequence * each, 1 + sequence * each - (-tokens // size))

    def request(sequence, history, tokens, settings):
        whole = history + tokens
        return NewRequestData(req_id=str(sequence), block_ids=(list(blocks(sequence, len(whole))),), mm_features=[],
                              sampling_params=sampling(settings, vocabulary), pooling_params=None, lora_request=None,
                              prompt_token_ids=whole, prefill_token_ids=whole, num_computed_tokens=len(history))

    prepared, told = [], [0, 0]
    if early:
        engine.model_executor.collective_rpc(gated, args=(count,))
        atexit.register(lambda: engine.model_executor.collective_rpc(release, args=(None,)))
        atexit.register(lambda: print(f"early passes: {told[1]} used, {told[0]} for nothing, {engine.model_executor.collective_rpc(freed)[0]} let go by the clock", flush=True))

    def reader(turn, parts):
        def read():
            answers = next(filter(None, engine.model_executor.collective_rpc(look, args=(turn,))), None)
            if answers:
                used = [(answers[name][:fed][-max(1, want) :], want) for name, fed, want in parts]
                return [None if -1 in part else part[:want] for part, want in used]

        return read

    def fits(ends, mode, moves, rows):
        return not mode and not moves and all(
            sequence in ends and 0 < len(history) <= ends[sequence] and len(tokens) <= 1 + early and tokens[-1] != -1 and resident[sequence][1] == settings
            for sequence, history, tokens, _, settings in rows)

    def prepare(mode, moves, rows):
        ends = {sequence: len(history) + len(tokens) for sequence, history, tokens, *_ in rows}
        guessing = sum(want > 1 for *_, want, _ in rows)
        if mode or moves or 10 * guessing <= len(rows) or not all(history and want for _, history, _, want, _ in rows):
            return
        if len(rows) * (1 + early) > budget or max(ends.values()) + 1 + early > length:
            return
        output, updates, turn, cached = SchedulerOutput.make_empty(), [], next(turns), []
        for sequence, end in ends.items():
            held, under = resident[sequence]
            need = -(-(end + 1 + early) // size)
            cached.append((str(sequence), (list(blocks(sequence, end + 1 + early)[held:]),) if need > held else None, end, 0))
            updates.append((str(sequence), end, [0] * (1 + early)))
            resident[sequence] = max(held, need), under
        ids, new_blocks, computed, outs = map(list, zip(*cached))
        output.scheduled_cached_reqs = CachedRequestData(ids, [], new_blocks, computed, outs)
        output.num_scheduled_tokens = dict.fromkeys(ids, 1 + early)
        output.total_num_scheduled_tokens, output.num_common_prefix_blocks = len(ids) * (1 + early), [0]
        prepared.append((ends, turn))
        engine.model_executor.collective_rpc(launch, args=(output, updates, {}, dict.fromkeys(ids, 1 + early), vocabulary, False, turn, True))

    def forward(mode, moves, rows):
        if prepared:
            ends, turn = prepared.pop()
            fills = [(str(sequence), len(history), tokens) for sequence, history, tokens, *_ in rows] if fits(ends, mode, moves, rows) else None
            good = all(engine.model_executor.collective_rpc(release, args=(fills,)))
            told[good] += 1
            if good:
                call = reader(turn, [(str(sequence), len(tokens), want) for sequence, _, tokens, want, _ in rows])
                prepare(mode, moves, rows)
                return call
        copied, needs, turn = {target for _, target, _ in moves}, {}, next(turns)
        finished, new_reqs, cached, updates, changes, spec = {str(s) for s in copied if s in resident}, [], [], [], {}, {}
        for sequence, history, tokens, want, settings in rows:
            name, start, end = str(sequence), len(history), len(history) + len(tokens)
            need, (held, under) = -(-end // size), resident.get(sequence, (0, []))
            if held and start and sequence not in copied:
                cached.append((name, (list(blocks(sequence, end)[held:]),) if need > held else None, start, 0))
                updates.append((name, start, tokens))
                if under != settings:
                    changes[name] = sampling(settings, vocabulary)
                need = max(held, need)
            else:
                sequence in resident and finished.add(name)
                new_reqs.append(request(sequence, history, tokens, settings))
            needs[sequence] = need, settings
            if spec_limit and 1 < want <= len(tokens) and want - 1 <= spec_limit:
                spec[name] = tokens[-(want - 1) :]
        output = SchedulerOutput.make_empty()
        output.finished_req_ids, output.scheduled_new_reqs, output.scheduled_spec_decode_tokens = finished, new_reqs, spec
        if cached:
            ids, new_blocks, computed, outs = map(list, zip(*cached))
            output.scheduled_cached_reqs = CachedRequestData(ids, [], new_blocks, computed, outs)
        output.num_scheduled_tokens = {str(sequence): len(tokens) for sequence, _, tokens, *_ in rows}
        output.total_num_scheduled_tokens, output.num_common_prefix_blocks = sum(output.num_scheduled_tokens.values()), [0]
        output.kv_cache_block_copies = [KVCacheBlockCopy(*p) for s, t, k in moves for p in zip(blocks(s, k), blocks(t, k))]
        needs = {**resident, **needs}
        resident.clear()
        engine.model_executor.collective_rpc(launch, args=(output, updates, changes, {str(r[0]): r[3] for r in rows}, vocabulary, bool(mode), turn))
        resident.update(needs)
        if early:
            prepare(mode, moves, rows)
        return reader(turn, [(str(sequence), max(1, want), want) for sequence, _, _, want, _ in rows])

    compiled = settings.compilation_config
    captured = compiled.max_prefill_cudagraph_capture_tokens or compiled.max_cudagraph_capture_size or 0
    alone = [(0, [], [0] * min(length, budget), 1, [0, 3, *b"0.5", 1, 3, *b"0.5"])]
    pair = [(sequence, [], [0] * min(length, budget // 2, captured // 2 + 1), 1, []) for sequence in range(2)]
    for rows in (alone, pair)[:count]:
        call = forward(0, [], rows)
        while (answers := call()) is None:
            pass
        if None in answers:
            raise ValueError("the model has no finite answer")
    return forward, 2 if compiled.cudagraph_mode else 1
