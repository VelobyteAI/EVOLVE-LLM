import atexit
from contextlib import suppress
from itertools import accumulate, cycle
from operator import eq

from blocks import Blocks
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


def shelve(worker, room):
    from vllm.v1.simple_kv_offload.cuda_mem_ops import CU_MEMCPY_SRC_ACCESS_ORDER_STREAM, build_params
    from vllm.v1.simple_kv_offload.worker import SimpleCPUOffloadWorker

    runner = worker.model_runner
    host = SimpleCPUOffloadWorker(runner.vllm_config, runner.kv_cache_config, room)
    host.register_kv_caches(runner.kv_caches_by_layer)
    card, memory, stream = host.gpu_kv_caches, host.cpu_kv_caches, host.store_stream
    ways = [build_params(*way, stream, CU_MEMCPY_SRC_ACCESS_ORDER_STREAM) for way in ((card, memory), (memory, card))]
    worker.shelf = host, stream, ways
    return host.num_cpu_blocks


def transfer(worker, back, sources, targets):
    import torch
    from vllm.v1.simple_kv_offload.cuda_mem_ops import copy_blocks

    _, stream, ways = worker.shelf
    stream.wait_stream(torch.cuda.current_stream())
    copy_blocks(sources, targets, ways[back])
    if back:
        torch.cuda.current_stream().wait_stream(stream)


def drafting(worker):
    from vllm.v1.worker.gpu.spec_decode.speculator import DraftModelSpeculator

    return isinstance(worker.model_runner.speculator, DraftModelSpeculator)


def draft(runner, state, index, places, reads, ends, wants, most):
    import torch
    from vllm.v1.worker.gpu.spec_decode.utils import get_drafter_hidden_states

    batch, states, device = state.input_batch, runner.req_states, index.device
    sizes, asked = (async_tensor_h2d(values, device=device) for values in (reads, [min(1, wants[name]) for name in batch.req_ids]))
    starts, width = async_tensor_h2d(ends, device=device) - sizes, max(reads)
    steps = torch.arange(width, device=device)
    spots = (starts[:, None] + steps).clamp(max=len(index) - 1)
    fed, chosen = batch.input_ids[places][spots], index[spots]
    right = ((fed[:, 1:] == chosen[:, :-1]) & (steps[1:] < sizes[:, None])).long().cumprod(1).sum(1)
    sampled, rejected = ((right + 1) * asked).int(), ((sizes - 1 - right) * asked).int()
    last = states.last_sampled_tokens.clone()
    last[batch.idx_mapping, 0] = index[starts + right]
    runner.speculator.prepare_propose(batch, sampled, rejected, runner.sampler)
    values = runner.sampler.sampling_states
    guesses = runner.speculator.propose(batch, state.attn_metadata, state.slot_mappings_by_layer, get_drafter_hidden_states(runner.model, state.hidden_states),
                                        state.aux_hidden_states, sampled, rejected, last, states.next_prefill_tokens, values.temperature.gpu, values.seeds.gpu,
                                        num_speculative_tokens=most, dp_sync_state=state.dp_sync_state)
    return torch.cat([rejected[:, None], guesses[:, :most]], 1).to("cpu", non_blocking=True)


def launch(worker, output, updates, changes, wants, vocabulary, plain, turn, held, most=None):
    import torch

    if held:
        torch.cuda.current_stream().wait_stream(worker.shelf[1])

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
                if shared := getattr(states.all_token_ids, "_uva_buf", None):
                    shared.np[index, start:end] = tokens
                else:
                    states.all_token_ids.stage_write(index, start, tokens)
                states.prefill_len.np[index] = end
            states.num_computed_tokens.stage_write_elem(index, start)
        if updates and not output.scheduled_new_reqs:
            states.apply_staged_writes()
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
        last = index if len(index) == len(ends) else index[async_tensor_h2d([end - 1 for end in ends], device=index.device)]
        states.last_sampled_tokens[batch.idx_mapping, 0] = last
        copy, done = torch.where(finite, index, -1).to("cpu", non_blocking=True), torch.cuda.Event()
        drafts = None if most is None else draft(runner, state, index, places, reads, ends, wants, most)
        done.record()
    spans = {name: slice(end - n, end) for name, n, end in zip(batch.req_ids, reads, ends)}
    worker.launched = {**getattr(worker, "launched", {}), turn: (done, copy, spans, wants, drafts)}


def look(worker, turn):
    done, copy, spans, wants, drafts = worker.launched[turn]
    if done.query():
        chosen, worker.drafts = copy.tolist(), {} if drafts is None else dict(zip(spans, drafts.tolist()))
        return {name: None if -1 in chosen[span] else chosen[span][: wants[name]] for name, span in spans.items()}


def drafted(worker):
    return worker.drafts


def open(config, limits, budget):
    count, length, vocabulary = limits
    shared = config.get("share", False)
    most = min(count, config.get("rows", count)) if shared else count
    ours = dict(model=config["model"], dtype=config["dtype"], max_model_len=length, max_num_seqs=most,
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
    size = specs[0].block_size
    each, spec_limit, resident, turns = -(-length // size), settings.num_speculative_tokens, {}, cycle(range(2))
    least = each if shared else count * each
    if cache.num_blocks <= least:
        raise ValueError(f"the cache has {cache.num_blocks} blocks and {least + 1} are needed")
    card, renewed = Blocks(range(1, cache.num_blocks), size), []
    if not shared:
        card.arrange([(sequence, sequence, 0, length) for sequence in range(count)])

    def blocks(sequence, tokens):
        return card.held.get(sequence, [])[: card.cover(tokens)]

    def hold(texts):
        renewed.extend(card.arrange(texts))

    places, room = config.get("places", 0), config.get("store_bytes", 0) // settings.parallel_config.world_size
    if places and not room:
        raise ValueError("places needs store_bytes, the host memory that all stored texts share")
    host = Blocks(range(engine.model_executor.collective_rpc(shelve, args=(room,))[0] if places else 0), size)
    leaving, arrived = {}, set()

    def carry(source, target, length):
        if target[0] and source[0]:
            host.share(source, target, length)
        elif target[0]:
            taken = host.take(target, length)
            if taken is None:
                return False
            for n, block in enumerate(blocks(source[1], length)):
                leaving[block] = max(min(size, length - n * size), leaving.get(block, 0))
            engine.model_executor.collective_rpc(transfer, args=(False, blocks(source[1], length), taken))
        else:
            arrived.add(target[1])
            engine.model_executor.collective_rpc(transfer, args=(True, host.held[source][: host.cover(length)], blocks(target[1], length)))

    def request(sequence, history, tokens, settings):
        whole = history + tokens
        return NewRequestData(req_id=str(sequence), block_ids=(blocks(sequence, min(length, len(whole) + ahead)),), mm_features=[],
                              sampling_params=sampling(settings, vocabulary), pooling_params=None, lora_request=None,
                              prompt_token_ids=whole, prefill_token_ids=whole, num_computed_tokens=len(history))

    learned = settings.speculative_config is not None and all(engine.model_executor.collective_rpc(drafting))
    ahead = spec_limit if learned else 0
    if learned and shared:
        raise ValueError("a learned drafter does not work with share yet")

    def forward(mode, moves, rows):
        copied, needs, turn = {target for _, target, _ in moves} | arrived, {}, next(turns)
        pairs = [pair for source, target, keep in moves for pair in zip(blocks(source, keep), blocks(target, keep))] + renewed
        held = bool(leaving) and (any(target in leaving for _, target in pairs) or any(
            offset < leaving.get(block, 0) for name, past, new, *_ in rows for block, offset in card.spots(name, len(past), len(past) + len(new))))
        held and leaving.clear()
        arrived.clear()
        renewed.clear()
        finished, new_reqs, cached, updates, changes, spec = {str(s) for s in copied if resident.pop(s, None)}, [], [], [], {}, {}
        for sequence, history, tokens, want, settings in rows:
            name, start, end = str(sequence), len(history), len(history) + len(tokens)
            own, (told, under) = blocks(sequence, min(length, end + ahead)), resident.pop(sequence, ([], []))
            if told and start and all(map(eq, told, own)):
                cached.append((name, (own[len(told) :],) if len(own) > len(told) else None, start, 0))
                updates.append((name, start, tokens))
                if under != settings:
                    changes[name] = sampling(settings, vocabulary)
                own = max(told, own, key=len)
            else:
                told and finished.add(name)
                new_reqs.append(request(sequence, history, tokens, settings))
            needs[sequence] = own, settings
            if spec_limit and 1 < want <= len(tokens) and want - 1 <= spec_limit:
                spec[name] = tokens[-(want - 1) :]
        while len(resident) + len(rows) > most:
            oldest = next(iter(resident))
            finished.add(str(oldest))
            del resident[oldest]
        output = SchedulerOutput.make_empty()
        output.finished_req_ids, output.scheduled_new_reqs, output.scheduled_spec_decode_tokens = finished, new_reqs, spec
        if cached:
            ids, new_blocks, computed, outs = map(list, zip(*cached))
            output.scheduled_cached_reqs = CachedRequestData(ids, [], new_blocks, computed, outs)
        output.num_scheduled_tokens = {str(sequence): len(tokens) for sequence, _, tokens, *_ in rows}
        output.total_num_scheduled_tokens, output.num_common_prefix_blocks = sum(output.num_scheduled_tokens.values()), [0]
        output.kv_cache_block_copies = [KVCacheBlockCopy(*pair) for pair in pairs]
        needs = {**resident, **needs}
        resident.clear()
        engine.model_executor.collective_rpc(launch, args=(output, updates, changes, {str(r[0]): r[3] for r in rows}, vocabulary, bool(mode), turn, held, ahead if learned else None))
        closed = {str(sequence): len(history) + len(tokens) for sequence, history, tokens, *_ in rows}
        resident.update(needs)
        names = list(output.num_scheduled_tokens)

        def read():
            answers = next(filter(None, engine.model_executor.collective_rpc(look, args=(turn,))), None)
            if answers and learned:
                forward.guesses = {int(name): (closed[name] - gone + 1, tokens) for name, (gone, *tokens) in engine.model_executor.collective_rpc(drafted)[0].items()}
            return answers and [answers[name] for name in names]

        return read

    compiled = settings.compilation_config
    captured = compiled.max_prefill_cudagraph_capture_tokens or compiled.max_cudagraph_capture_size or 0
    alone = [(0, [], [0] * min(length, budget), 1, [0, 3, *b"0.5", 1, 3, *b"0.5"])]
    pair = [(sequence, [], [0] * min(length, budget // 2, captured // 2 + 1, (cache.num_blocks - 1) // 2 * size), 1, []) for sequence in range(2)]
    for rows in (alone, pair)[:most]:
        shared and hold([(sequence, sequence, 0, len(tokens)) for sequence, _, tokens, *_ in rows])
        call = forward(0, [], rows)
        while (answers := call()) is None:
            pass
        if None in answers:
            raise ValueError("the model has no finite answer")
    shared and hold([(sequence, sequence, 0, 0) for sequence in range(2)])
    return forward, 2 if compiled.cudagraph_mode else 1, [(config["store"], places, 0)] if places else [], carry, *([((cache.num_blocks - 1) * size, size, most, hold)] if shared else [])
