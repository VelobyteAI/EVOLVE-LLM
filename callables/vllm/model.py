import atexit
import os
import sys
from collections import deque
from contextlib import suppress
from itertools import accumulate, cycle
from operator import eq

from blocks import Blocks
from errors import tell
from vllm.engine.arg_utils import EngineArgs
from vllm.sampling_params import SamplingParams
from vllm.utils.torch_utils import async_tensor_h2d
from vllm.v1.core.kv_cache_utils import KVCacheBlockCopy
from vllm.v1.core.sched.output import CachedRequestData, NewRequestData, SchedulerOutput
from vllm.v1.engine.core import EngineCore
from vllm.v1.executor.abstract import Executor
from vllm.v1.kv_cache_interface import is_full_attention_spec

STRIKES = 3
MENU = dict.fromkeys(("temperature", "top_p", "top_k", "min_p", "seed"), {"form": "number", "state": "same"})


SETTINGS = 256


def spelled(words):
    names, at = list(MENU), 0
    while at < len(words):
        place, size = words[at : at + 2]
        yield names[place], bytes(words[at + 2 : at + 2 + size])
        at += 2 + size


def sampling(words, vocabulary):
    given = {}
    for name, text in spelled(words):
        with suppress(ValueError):
            if MENU[name]["form"] == "number" and float(text) == float(text):
                given[name] = float(text)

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


def drafted(worker, *rest):
    try:
        return draft(worker.model_runner, *rest)
    except Exception as error:
        tell(error)


def launch(worker, output, updates, changes, wants, vocabulary, plain, turn, held, masks, most=None):
    import torch

    worker.launched = {other: call for other, call in getattr(worker, "launched", {}).items() if other != turn}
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
    worker.passed = state, output, wants, vocabulary, turn, most
    if masks is not None:
        choose(worker, *masks)


def choose(worker, bits, firsts):
    import numpy as np
    import torch
    import xgrammar

    runner, (state, output, wants, vocabulary, turn, most) = worker.model_runner, worker.passed
    worker.passed, states = None, runner.req_states
    with torch.inference_mode():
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
        shaped = {end - wants[n] + i: firsts[n] + i for n, end in zip(batch.req_ids, ends) if n in firsts for i in range(wants[n])}
        parts, start = [], 0
        for part, row, spot in zip(*(whole.split(1024) for whole in (state.hidden_states[places], rows, batch.positions[places]))):
            logits = runner.model.compute_logits(part)
            if logits.shape[-1] != vocabulary:
                raise ValueError(f"the model has {logits.shape[-1]} tokens and the worker expects {vocabulary}")
            if own := {at - start: bit for at, bit in shaped.items() if start <= at < start + len(part)}:
                mask = np.full((len(part), bits.shape[1]), -1, np.int32)
                mask[list(own)] = bits.numpy()[list(own.values())]
                xgrammar.apply_token_bitmask_inplace(logits, async_tensor_h2d(mask, device=logits.device), indices=list(own))
            start += len(part)
            value, index = logits.max(-1)
            if warm.np[batch.idx_mapping_np].any():
                drawn, _ = runner.sampler.sample(logits, row, batch.idx_mapping, batch.idx_mapping_np, spot, None, None, None)
                index = torch.where((warm.gpu[row] == 0) | ~value.isfinite(), index, drawn)
            parts.append((value, index))
        finite, index = torch.cat([value.isfinite() for value, _ in parts]), torch.cat([index for _, index in parts])
        last = index if len(index) == len(ends) else index[async_tensor_h2d([end - 1 for end in ends], device=index.device)]
        states.last_sampled_tokens[batch.idx_mapping, 0] = last
        copy, done = torch.where(finite, index, -1).to("cpu", non_blocking=True), torch.cuda.Event()
        drafts = None if most is None else drafted(worker, state, index, places, reads, ends, wants, most)
        done.record()
    spans = {name: slice(end - n, end) for name, n, end in zip(batch.req_ids, reads, ends)}
    worker.launched[turn] = (done, copy, spans, wants, drafts)


def look(worker, turn):
    done, copy, spans, wants, drafts = worker.launched[turn]
    if done.query():
        chosen = copy.tolist()
        answers = {name: None if -1 in chosen[span] else chosen[span][: wants[name]] for name, span in spans.items()}
        return answers, None if drafts is None else {name: guess for name, guess in zip(spans, drafts.tolist()) if answers[name]}


def suits(settings, model):
    from transformers import PretrainedConfig

    head = settings.speculative_config
    if head.method != "eagle3":
        raise ValueError(f"the drafter is of the kind {head.method}, and only eagle3 is tried")
    own, target = (config.hf_config.get_text_config() for config in (head.draft_model_config, settings.model_config))
    for field in ("hidden_size", "vocab_size"):
        if getattr(own, field) != getattr(target, field):
            raise ValueError(f"the drafter {head.model} does not fit the model: its {field} is {getattr(own, field)} and the model's is {getattr(target, field)}")
    made, _ = PretrainedConfig.get_config_dict(head.model, revision=head.revision)
    made = made.get("speculators_config", {}).get("verifier", {}).get("name_or_path")
    if made and not any(os.path.isdir(name) for name in (made, model)) and made != model:
        raise ValueError(f"the drafter {head.model} was made for {made}, and the model is {model}")
    print(f"the drafter {head.model} was made for {made or 'a model it does not name'}, and the model is {model}", file=sys.stderr, flush=True)


def whole(settings):
    from safetensors import safe_open
    from transformers.utils import cached_file

    head = settings.speculative_config
    path = cached_file(head.model, "model.safetensors", revision=head.revision, _raise_exceptions_for_missing_entries=False)
    if path is None:
        return print(f"the drafter {head.model} is not one file model.safetensors, so nobody checks that it is whole", file=sys.stderr, flush=True)
    with safe_open(path, "pt") as file:
        names = list(file.keys())
    layers = head.draft_model_config.hf_config.get_text_config().num_hidden_layers
    parts = {"fc.weight": 1, **{f"{part}_proj.weight": layers for part in ("q", "k", "v", "o", "gate", "up", "down")}}
    missing = [part for part, count in parts.items() if sum(name.endswith(part) for name in names) < count]
    if missing:
        raise ValueError(f"the drafter {head.model} is not whole: {', '.join(missing)} are missing in its file")


def open(config, limits, budget):
    count, length, vocabulary = limits
    shared = config.get("share", False)
    most = min(count, config.get("rows", count)) if shared else count
    ours = dict(model=config["model"], dtype=config["dtype"], max_model_len=length, max_num_seqs=most,
                max_num_batched_tokens=budget, enable_prefix_caching=False, async_scheduling=False)
    settings = EngineArgs(**config.get("engine", {}) | ours).create_engine_config()
    if not getattr(settings, "use_v2_model_runner", True) or settings.parallel_config.world_size_across_dp != settings.parallel_config.tensor_parallel_size:
        raise ValueError("this callable needs model runner V2 and tensor parallelism only")
    learned = settings.speculative_config is not None and all(settings.speculative_config.draft_model_config is not other for other in (None, settings.model_config))
    if learned and shared:
        raise ValueError("a learned drafter does not work with share yet")
    learned and suits(settings, config["model"])
    engine = EngineCore(settings, Executor.get_class(settings), log_stats=False)
    atexit.register(engine.shutdown)
    if learned and not all(engine.model_executor.collective_rpc(drafting)):
        raise ValueError("vLLM runs no drafter, though one is configured")
    learned and whole(settings)
    cache = engine.scheduler.kv_cache_config
    specs = [group.kv_cache_spec for group in cache.kv_cache_groups]
    if len(specs) != 1 or not is_full_attention_spec(specs[0]):
        raise ValueError("this callable needs a model with one kind of full attention")
    size = specs[0].block_size
    each, spec_limit, resident, turns = -(-length // size), settings.num_speculative_tokens, {}, cycle(range(2))
    least = each if shared else count * each
    if cache.num_blocks <= least:
        raise ValueError(f"the cache has {cache.num_blocks} blocks and {least + 1} are needed")
    ahead, strikes, poor, origins = spec_limit if learned else 0, 0, set(), deque()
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
    leaving, arrived, named, lasts, delayed, schemas = {}, set(), set(), {}, [], None
    if config.get("schemas"):
        from schemas import MENU as FIELDS, UNUSABLE, Schemas

        global SETTINGS
        schemas, SETTINGS = Schemas(settings, vocabulary, config, count), 32000
        MENU.update(FIELDS)

    def judge(call, guesses, names):
        nonlocal strikes
        ended = None
        while ended is not call:
            ended, moved = origins.popleft()
            gone = {place for place, source in moved.items() if source in poor}
            poor.difference_update(moved)
            poor.update(gone)
        if guesses is None:
            poor.update((0, int(name)) for name in names)
            strikes += 1
            print("the drafter failed, so these texts get no guesses until they are computed anew", file=sys.stderr, flush=True)
            strikes == STRIKES and print(f"the drafter failed {STRIKES} times in a row and is not called any more", file=sys.stderr, flush=True)
        elif strikes < STRIKES:
            strikes = 0
            return {name: guess for name, guess in guesses.items() if (0, int(name)) not in poor}
        return {}

    def carry(source, target, length):
        learned and strikes < STRIKES and origins.append((None, {target: source if length else None}))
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

    def shapes(rows):
        verdicts, shaped = {}, []
        for sequence, history, tokens, want, words in rows if schemas else ():
            begun = schemas.begin(sequence, dict(spelled(words)), history, tokens) if words else None
            if want and begun in (False, UNUSABLE):
                verdicts[str(sequence)] = None if begun is UNUSABLE else False
            elif want and begun:
                start = min(begun[1].begins, len(history))
                shaped.append((sequence, begun, start, history[start:] + tokens, want))
        return verdicts, shaped

    def masked(shaped, verdicts, others):
        known = [(s, begun, start, tokens[:-1] + [lasts[s]] if tokens[-1] == -1 else tokens, want) for s, begun, start, tokens, want in shaped
                 if tokens[-1] != -1 or lasts.get(s) is not None]
        bits, firsts, late = schemas.mask(known, others) if known else (None, {}, {})
        verdicts.update({str(s): False for s, *_ in shaped if s not in firsts}, **{str(s): verdict for s, verdict in late.items()})
        return bits, {str(sequence): first for sequence, first in firsts.items()}

    def decide():
        while delayed:
            engine.model_executor.collective_rpc(choose, args=masked(*delayed.pop()))

    def forward(mode, moves, rows):
        pairs = [pair for source, target, keep in moves for pair in zip(blocks(source, keep), blocks(target, keep))] + renewed
        renewed.clear()
        decide()
        verdicts, shaped = shapes(rows)
        open_end, others = any(tokens[-1] == -1 for *_, tokens, _ in shaped), len(shaped) + len(verdicts) < len(rows)
        copied, needs, turn = {target for _, target, _ in moves} | arrived, {}, next(turns)
        held = bool(leaving) and (any(target in leaving for _, target in pairs) or any(
            offset < leaving.get(block, 0) for name, past, new, *_ in rows for block, offset in card.spots(name, len(past), len(past) + len(new))))
        arrived.clear()
        finished, new_reqs, cached, updates, changes, spec = {str(s) for s in copied if resident.pop(s, None)}, [], [], [], {}, {}
        for sequence, history, tokens, want, settings in rows:
            name, start, end = str(sequence), len(history), len(history) + len(tokens)
            own, (told, under) = blocks(sequence, min(length, end + ahead)), resident.pop(sequence, ([], []))
            if told and start and all(map(eq, told, own)) and (not shared or len(told) <= len(own)):
                cached.append((name, (own[len(told) :],) if len(own) > len(told) else None, start, 0))
                updates.append((name, start, tokens))
                if under != settings:
                    changes[name] = sampling(settings, vocabulary)
                own = max(told, own, key=len)
            else:
                if tokens == [-1]:
                    raise RuntimeError("the text before a token still to come is not there any more")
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
        finished |= named - set(map(str, needs))
        named.update(map(str, needs))
        resident.clear()
        drafts, mine = learned and strikes < STRIKES, object()
        if drafts:
            origins.append((None, {(0, target): (0, source) for source, target, _ in moves}))
            origins.append((mine, {(0, sequence): None for sequence, history, *_ in rows if not history}))
        engine.model_executor.collective_rpc(launch, args=(output, updates, changes, {str(r[0]): r[3] for r in rows}, vocabulary, bool(mode), turn, held, None if open_end else masked(shaped, verdicts, others), ahead if drafts else None))
        held and leaving.clear()
        open_end and delayed.append((shaped, verdicts, others))
        resident.update(needs)
        named.intersection_update(map(str, needs))
        names, ends = list(output.num_scheduled_tokens), [len(history) + len(tokens) for _, history, tokens, *_ in rows]

        def read():
            if delayed and delayed[-1][0] is shaped:
                decide()
            answers, guesses = next(filter(None, engine.model_executor.collective_rpc(look, args=(turn,))), (None, None))
            if answers:
                told = {name: verdicts.get(name, answers[name]) for name in names}
                told.update((name, verdict.judge(answers[name])) for name, verdict in told.items() if hasattr(verdict, "judge"))
                lasts.update((int(name), told[name][-1] if told[name] else None) for name, answer in answers.items() if answer)
                guesses = judge(mine, guesses, names) if drafts else {}
                read.guesses = {row: (ends[row] - gone + 1, tokens) for row, name in enumerate(names) if name in guesses for gone, *tokens in [guesses[name]]}
                return [told[name] for name in names]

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
    begins, shape = b'{"from": 8}', b'{"type": "json_object"}'
    words = [len(MENU) - 2, len(shape), *shape, len(MENU) - 1, len(begins), *begins]
    answers = [False] if schemas else []
    while answers == [False]:
        shared and hold([(0, 0, 0, 8)])
        call = forward(0, [], [(0, [], [0] * 8, 1, words)])
        while (answers := call()) is None:
            pass
    if None in answers:
        raise ValueError("no answer under a schema")
    shared and hold([(sequence, sequence, 0, 0) for sequence in range(2)])
    if not shared:
        print(f"the cache holds {(cache.num_blocks - 1) // each} texts of {length} tokens, and capacity is {count}", file=sys.stderr, flush=True)
    return forward, 2 if compiled.cudagraph_mode else 1, [(config["store"], places, 0)] if places else [], carry, *([((cache.num_blocks - 1) * size, size, most, hold)] if shared else [])
