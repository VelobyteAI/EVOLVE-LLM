import atexit
import os
import sys
import time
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
USUAL = {"temperature": 0, "top_p": 1, "top_k": 0, "min_p": 0, "seed": 0}
NEUTRAL = {"repetition_penalty": 1, "presence_penalty": 0, "frequency_penalty": 0, "skip_special_tokens": True}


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

    def within(name, low, high):
        return min(max(given.get(name, USUAL[name]), low), high)

    return SamplingParams(temperature=within("temperature", 0, 2), top_p=within("top_p", 1e-6, 1), min_p=within("min_p", 0, 1),
                          top_k=int(within("top_k", -1, vocabulary)), seed=int(within("seed", -(2**53), 2**53)), max_tokens=1)


def needs_menu(config):
    if config.get("adapters"):
        return "without it nobody could ask for an adapter"
    return "with defaults nobody could ask for the most likely token without it" if config.get("defaults") else None


def follow(model, vocabulary):
    asked = model.get_diff_sampling_param()
    USUAL.update({"temperature": 1, **{name: value for name, value in asked.items() if name in USUAL}})
    used = sampling([], vocabulary)
    print(f"where a client sends nothing, the model's own settings count: {', '.join(f'{name} {getattr(used, name)}' for name in USUAL if name != 'seed')}", file=sys.stderr, flush=True)
    left = [f"{name} {value}" for name, value in asked.items() if name not in USUAL and value != NEUTRAL.get(name)]
    left and print(f"the model also asks for {', '.join(left)}, which this callable does not apply", file=sys.stderr, flush=True)


def gated(worker, rows):
    from gate import Gate

    worker.gate = Gate(rows)


def watched(worker):
    return worker.gate.watched()


def freed(worker):
    return worker.gate.freed()


def shut(worker):
    worker.gate.close()


def release(worker, fills):
    gate, states = worker.gate, worker.model_runner.req_states
    good = fills is not None and gate.fresh()
    try:
        if good:
            starts, picks, places = worker.prepared
            for name, start, tokens in fills:
                place, (row, first) = states.req_id_to_index[name], places[name]
                states.all_token_ids._uva_buf.np[place, start : start + len(tokens)] = tokens
                starts[row] = start
                picks[first[0]] = first[1] + len(tokens) - 1
            good = gate.fresh()
    finally:
        gate.go()
    return good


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


def launch(worker, output, updates, changes, wants, vocabulary, plain, turn, held, masks, early=False, most=None):
    import torch

    worker.launched = {other: call for other, call in getattr(worker, "launched", {}).items() if other != turn}
    if held:
        torch.cuda.current_stream().wait_stream(worker.shelf[1])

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
    worker.passed = state, output, wants, vocabulary, turn, (updates, starts) if early else None, most
    if masks is not None:
        choose(worker, *masks)


def choose(worker, bits, firsts):
    import numpy as np
    import torch
    import xgrammar

    runner, (state, output, wants, vocabulary, turn, early, most) = worker.model_runner, worker.passed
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
        if early:
            picks = next(worker.gate.picks)
            picks.np[:] = -1
            updates, starts = early
            order = {name: row for row, (name, *_) in enumerate(updates)}
            worker.prepared = starts, picks.np, {name: (order[name], (at, end - n)) for at, (name, n, end) in enumerate(zip(batch.req_ids, reads, ends))}
        if early:
            picked, before = picks.uva(len(ends)), states.last_sampled_tokens[batch.idx_mapping, 0]
        last = torch.where(picked < 0, before, index[picked.clamp(min=0)]) if early else index if len(index) == len(ends) else index[async_tensor_h2d([end - 1 for end in ends], device=index.device)]
        states.last_sampled_tokens[batch.idx_mapping, 0] = last
        copy, done = torch.where(finite, index, -1).to("cpu", non_blocking=True), torch.cuda.Event()
        drafts = None if most is None else drafted(worker, state, index, places, reads, ends, wants, most)
        done.record()
    spans = {name: slice(end - n, end) for name, n, end in zip(batch.req_ids, reads, ends)}
    worker.launched[turn] = done, copy, spans, wants, drafts


def look(worker, turn):
    done, copy, spans, wants, drafts = worker.launched[turn]
    if done.query():
        chosen = copy.tolist()
        answers = {name: chosen[span] for name, span in spans.items()}
        return answers, None if drafts is None else {name: guess for name, guess in zip(spans, drafts.tolist()) if wants[name] and -1 not in answers[name]}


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
    adapters = None
    if config.get("adapters"):
        from adapters import Adapters

        adapters = Adapters(config)
    if config.get("defaults") not in (None, "model"):
        raise ValueError('defaults can only be "model"')
    shared = config.get("share", False)
    most = min(count, config.get("rows", count)) if shared else count
    ours = dict(model=config["model"], dtype=config["dtype"], max_model_len=length, max_num_seqs=most,
                max_num_batched_tokens=budget, enable_prefix_caching=False, async_scheduling=False)
    settings = EngineArgs(**config.get("engine", {}) | ours | (adapters.wanted if adapters else {})).create_engine_config()
    if adapters:
        adapters.suits(settings.model_config.dtype)
    if not getattr(settings, "use_v2_model_runner", True) or settings.parallel_config.world_size_across_dp != settings.parallel_config.tensor_parallel_size:
        raise ValueError("this callable needs model runner V2 and tensor parallelism only")
    config.get("defaults") and follow(settings.model_config, vocabulary)
    early = config.get("early_room", 0)
    if early:
        if settings.parallel_config.world_size > 1 or settings.num_speculative_tokens or any(config.get(other) for other in ("share", "places", "schemas")):
            raise ValueError("early_room works with one card, without speculative_config, share, places and schemas")
        from gate import widen

        os.environ["CUDA_MODULE_LOADING"] = "EAGER"
        widen()
    learned = settings.speculative_config is not None and all(settings.speculative_config.draft_model_config is not other for other in (None, settings.model_config))
    if learned and shared:
        raise ValueError("a learned drafter does not work with share yet")
    learned and suits(settings, config["model"])
    engine = EngineCore(settings, Executor.get_class(settings), log_stats=False)
    atexit.register(engine.shutdown)
    if learned and not all(engine.model_executor.collective_rpc(drafting)):
        raise ValueError("vLLM runs no drafter, though one is configured")
    learned and whole(settings)
    if adapters:
        adapters.load(engine.model_executor)
        MENU.update(adapters.menu)
    cache = engine.scheduler.kv_cache_config
    specs = [group.kv_cache_spec for group in cache.kv_cache_groups]
    if len(specs) != 1 or not is_full_attention_spec(specs[0]):
        raise ValueError("this callable needs a model with one kind of full attention")
    size = specs[0].block_size
    each, spec_limit, resident, turns = -(-length // size), settings.num_speculative_tokens, {}, cycle(range(4 if early else 2))
    least = each if shared else count * each
    if cache.num_blocks <= least:
        raise ValueError(f"the cache has {cache.num_blocks} blocks and {least + 1} are needed")
    ahead, strikes, poor, origins = spec_limit if learned else 0, 0, set(), deque()
    card, renewed, gone = Blocks(range(1, cache.num_blocks), size), [], set()
    if not shared:
        card.arrange([(sequence, sequence, 0, length) for sequence in range(count)])

    def blocks(sequence, tokens):
        return card.held.get(sequence, [])[: card.cover(tokens)]

    def hold(texts):
        renewed.extend(card.arrange(texts))
        gone.difference_update(sequence for sequence, source, keep, _ in texts if source != sequence or not keep)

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
            gone.discard(target[1])
            engine.model_executor.collective_rpc(transfer, args=(True, host.held[source][: host.cover(length)], blocks(target[1], length)))

    def worn(settings):
        return adapters and adapters.of(spelled(settings))

    def request(sequence, history, tokens, settings):
        whole = history + tokens
        return NewRequestData(req_id=str(sequence), block_ids=(blocks(sequence, min(length, len(whole) + ahead)),), mm_features=[],
                              sampling_params=sampling(settings, vocabulary), pooling_params=None, lora_request=worn(settings),
                              prompt_token_ids=whole, prefill_token_ids=whole, num_computed_tokens=len(history))

    prepared, tally, stalls = [], [0, 0], []
    compiled = settings.compilation_config
    captured = max(compiled.prefill_cudagraph_capture_token_sizes or [0]) or compiled.max_prefill_cudagraph_capture_tokens or compiled.max_cudagraph_capture_size or 0
    if early and not (compiled.cudagraph_mode and compiled.cudagraph_mode.name == "FULL" and captured):
        raise ValueError("early_room needs cudagraph_mode FULL and max_prefill_cudagraph_capture_tokens")
    if early:
        engine.model_executor.collective_rpc(gated, args=(count,))
        atexit.register(lambda: engine.model_executor.collective_rpc(shut))
        atexit.register(lambda: print(f"early passes: {tally[1]} used, {tally[0]} for nothing, {engine.model_executor.collective_rpc(freed)[0]} let go by the clock", flush=True))

    def reader(turn, parts, shaped=None, verdicts={}, ends=(), mine=None):
        def read():
            if delayed and delayed[-1][0] is shaped:
                decide()
            answers, guesses = next(filter(None, engine.model_executor.collective_rpc(look, args=(turn,))), (None, None))
            if answers:
                used = {name: answers[name][:fed][-max(1, want) :] for name, fed, want in parts}
                own = {name: None if -1 in used[name] else used[name][:want] for name, _, want in parts}
                told = {name: verdicts.get(name, answer) for name, answer in own.items()}
                told.update((name, verdict.judge(own[name])) for name, verdict in told.items() if hasattr(verdict, "judge"))
                lasts.update((int(name), told[name][-1] if told[name] else None) for name, answer in own.items() if answer)
                guesses = judge(mine, guesses, list(own)) if mine else {}
                read.guesses = {row: (ends[row] - gone + 1, tokens) for row, name in enumerate(own) if name in guesses for gone, *tokens in [guesses[name]]}
                return list(told.values())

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
        if len(stalls) > 2 or len(rows) * (1 + early) > min(budget, captured) or max(ends.values()) + 1 + early > length:
            return
        if not all(engine.model_executor.collective_rpc(watched)):
            stalls.extend((0, 0, 0))
            print("the clock that lets the card go is dead, so no pass is launched early any more", flush=True)
            return
        begun = time.monotonic()
        output, updates, turn, cached = SchedulerOutput.make_empty(), [], next(turns), []
        for sequence, end in ends.items():
            told, under = resident[sequence]
            own = max(told, blocks(sequence, end + 1 + early), key=len)
            cached.append((str(sequence), (own[len(told) :],) if len(own) > len(told) else None, end, 0))
            updates.append((str(sequence), end, [0] * (1 + early)))
            resident[sequence] = own, under
        ids, new_blocks, computed, outs = map(list, zip(*cached))
        output.scheduled_cached_reqs = CachedRequestData(ids, [], new_blocks, computed, outs)
        output.num_scheduled_tokens = dict.fromkeys(ids, 1 + early)
        output.total_num_scheduled_tokens, output.num_common_prefix_blocks = len(ids) * (1 + early), [0]
        try:
            engine.model_executor.collective_rpc(launch, args=(output, updates, {}, dict.fromkeys(ids, 1 + early), vocabulary, False, turn, False, (None, {}), True))
        except Exception as error:
            tell(error)
            engine.model_executor.collective_rpc(release, args=(None,))
            resident.clear()
            stalls.append(turn)
            return
        prepared.append((ends, turn))
        if time.monotonic() - begun > 0.5:
            stalls.append(turn)
            print(f"launching a pass early held up the host, for the {len(stalls)}. time of 3", flush=True)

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

    def beside(call, kept, count):
        def read():
            answers = call()
            if answers is not None:
                read.guesses, whole = {kept[row]: guess for row, guess in call.guesses.items()}, [None] * count
                for place, answer in zip(kept, answers, strict=True):
                    whole[place] = answer
                return whole

        return read

    def forward(mode, moves, rows):
        if prepared:
            ends, turn = prepared.pop()
            fills = [(str(sequence), len(history), tokens) for sequence, history, tokens, *_ in rows] if fits(ends, mode, moves, rows) else None
            good = all(engine.model_executor.collective_rpc(release, args=(fills,)))
            tally[good] += 1
            if good:
                call = reader(turn, [(str(sequence), len(tokens), want) for sequence, _, tokens, want, _ in rows])
                prepare(mode, moves, rows)
                return call
        try:
            decide()
        except Exception:
            renewed.clear()
            raise
        (verdicts, shaped), count, kept = shapes(rows), len(rows), None
        gone.difference_update([target for _, target, _ in moves], [sequence for sequence, history, *_ in rows if not history])
        verdicts.update((str(sequence), None) for sequence, *_ in rows if sequence in gone)
        lost = {int(name) for name, verdict in verdicts.items() if verdict is None}
        if lost:
            gone.update(lost)
            spoilt = {block for sequence in lost for block in blocks(sequence, length)}
            renewed[:] = [pair for pair in renewed if pair[1] not in spoilt]
            kept, moves = [place for place, row in enumerate(rows) if row[0] not in lost], [move for move in moves if move[1] not in lost]
            if not kept:
                return [None] * count
            rows, shaped = [rows[place] for place in kept], [row for row in shaped if row[0] not in lost]
            verdicts = {name: verdict for name, verdict in verdicts.items() if verdict is not None}
        pairs = [pair for source, target, keep in moves for pair in zip(blocks(source, keep), blocks(target, keep))] + renewed
        renewed.clear()
        open_end, others = any(tokens[-1] == -1 for *_, tokens, _ in shaped), len(shaped) + len(verdicts) < len(rows)
        copied, needs, turn = {target for _, target, _ in moves} | arrived, {}, next(turns)
        held = bool(leaving) and (any(target in leaving for _, target in pairs) or any(
            offset < leaving.get(block, 0) for name, past, new, *_ in rows for block, offset in card.spots(name, len(past), len(past) + len(new))))
        arrived.clear()
        finished, new_reqs, cached, updates, changes, spec = {str(s) for s in copied if resident.pop(s, None)}, [], [], [], {}, {}
        for sequence, history, tokens, want, settings in rows:
            name, start, end = str(sequence), len(history), len(history) + len(tokens)
            own, (told, under) = blocks(sequence, min(length, end + ahead)), resident.pop(sequence, ([], []))
            if told and start and all(map(eq, told, own)) and (not shared or len(told) <= len(own)) and worn(under) == worn(settings):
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
        engine.model_executor.collective_rpc(launch, args=(output, updates, changes, {str(r[0]): r[3] for r in rows}, vocabulary, bool(mode), turn, held, None if open_end else masked(shaped, verdicts, others), False, ahead if drafts else None))
        held and leaving.clear()
        open_end and delayed.append((shaped, verdicts, others))
        resident.update(needs)
        named.intersection_update(map(str, needs))
        if early:
            prepare(mode, moves, rows)
        call = reader(turn, [(str(sequence), max(1, want), want) for sequence, _, _, want, _ in rows], shaped, verdicts, [len(history) + len(tokens) for _, history, tokens, *_ in rows], mine if drafts else None)
        return beside(call, kept, count) if kept else call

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
