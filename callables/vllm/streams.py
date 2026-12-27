import atexit
import json
from bisect import bisect_left
from collections import deque
from itertools import count
from os import replace
from time import monotonic

from vllm.engine.arg_utils import EngineArgs
from vllm.sampling_params import SamplingParams
from vllm.v1.engine import EngineCoreRequest
from vllm.v1.engine.core import EngineCore
from vllm.v1.executor.abstract import Executor

DRAWS = True
open_file = open
LATER = [-1]
ASIDE = -1


class Side:
    def __init__(self, text):
        self.text, self.token = text, None


class Stream:
    def __init__(self, request, start, goal):
        self.request, self.start, self.goal, self.told, self.asked, self.heirs = request, start, goal, [], 0, []

    def waits(self):
        return self.request.status.name in ("WAITING", "PREEMPTED")

    def reaches(self, end):
        return len(self.told) > end - self.start

    def goes_on(self, history, tokens):
        begun = len(history) - self.start
        return begun >= 0 and (tokens == LATER or tokens == self.told[begun : begun + len(tokens)])

    def chosen(self, first, last):
        return self.told[first - self.start : last - self.start + 1]


class Streams:
    def __init__(self, engine, length, bank, counts=None):
        self.engine, self.length, self.bank, self.counts, self.written = engine, length, bank, counts, 0.0
        self.counted = dict(texts=0, prompt=0, cached=0, chosen=0, rounds=0, given_up=0)
        self.live, self.names, self.calls, self.numbers, self.idle, self.aside, self.moved, self.leaving = {}, {}, count(1), count(), 0, deque(), set(), []

    def begin(self, sequence, text, goal):
        self.leave(sequence)
        name = str(next(self.numbers))
        told = SamplingParams(temperature=0.0, max_tokens=self.length + 1 - len(text), ignore_eos=True, detokenize=False)
        asked = EngineCoreRequest(request_id=name, prompt_token_ids=text, mm_features=None, sampling_params=told, pooling_params=None,
                                  arrival_time=0.0, lora_request=None, cache_salt=None, data_parallel_rank=None)
        request, wave = self.engine.preprocess_add_request(asked)
        self.engine.add_request(request, wave)
        self.live[sequence] = self.names[name] = stream = Stream(request, len(text), goal)
        return stream

    def leave(self, sequence):
        if stream := self.live.pop(sequence, None):
            self.leaving.append(stream)

    def end(self, sequence):
        self.leave(sequence)
        self.part()

    def part(self, at_once=False):
        gone = [stream for stream in self.leaving if stream.reaches(stream.goal) and (at_once or not any(heir.waits() for heir in stream.heirs))]
        self.leaving = [stream for stream in self.leaving if stream not in gone]
        self.engine.abort_requests([stream.request.request_id for stream in gone])
        for stream in gone:
            del self.names[stream.request.request_id]
            self.forget(stream.request.block_hashes)
        return gone

    def forget(self, hashes):
        kept = max((bisect_left(range(min(len(hashes), len(held))), True, key=lambda n: hashes[n] != held[n])
                    for held in (stream.request.block_hashes for stream in [*self.live.values(), *self.leaving])), default=0)
        manager = self.engine.scheduler.kv_cache_manager
        for one in hashes[kept:]:
            for group in range(len(manager.coordinator.single_type_managers)):
                while found := manager.block_pool.get_cached_block(one, [group]):
                    manager.evict_blocks({block.block_id for block in found})

    def write(self):
        with open_file(f"{self.counts}.new", "w") as file:
            json.dump(self.counted, file)
        replace(f"{self.counts}.new", self.counts)
        self.written = monotonic()

    def spare(self):
        self.counted["given_up"] += 1
        idle = [sequence for sequence, stream in self.live.items() if stream.reaches(stream.goal)]
        if not idle:
            raise RuntimeError("no room for another text")
        self.end(min(idle, key=lambda sequence: self.live[sequence].asked))

    def turn(self):
        scheduler = self.engine.scheduler
        begun = [stream for stream in self.names.values() if stream.request.status.name == "RUNNING"]
        scheduler.running[:] = [stream.request for stream in begun if len(stream.told) <= stream.goal - stream.start + self.bank * (stream not in self.leaving)]
        asked = bool(scheduler.waiting or scheduler.running)
        outputs, computed = self.engine.step_fn()
        for told in (outputs or {}).values():
            for output in told.outputs:
                if output.num_nans_in_logits:
                    raise ValueError("the model has no finite answer")
                if stream := self.names.get(output.request_id):
                    stream.told += output.new_token_ids
                    self.counted["chosen"] += len(output.new_token_ids)
                    if read := output.prefill_stats:
                        self.counted["texts"] += 1
                        self.counted["prompt"] += read.num_prompt_tokens
                        self.counted["cached"] += read.num_cached_tokens
        self.counted["rounds"] += bool(computed)
        if self.counts and monotonic() > self.written + 0.5:
            self.write()
        self.idle = self.idle + 1 if asked and not computed and not outputs else 0
        if self.idle > self.engine.batch_queue_size:
            self.idle = 0
            self.part(at_once=True) or self.spare()
        self.part()

    def forward(self, mode, moves, rows):
        moved, self.moved, call, answers = self.moved | {target for _, target, _ in moves}, set(), next(self.calls), []
        for sequence, history, tokens, want, _, draw in rows:
            fed = len(history) + len(tokens)
            end, stream, before = fed + draw, self.live.get(sequence), []
            first = end + 1 - max(1, want)
            if not stream or sequence in moved or first < stream.start or not stream.goes_on(history, tokens):
                text = self.told_by(stream, history) + tokens
                before = [Side(text[:n]) for n in range(first, fed)]
                self.aside += before
                stream, first = self.begin(sequence, text, end), max(first, fed)
            stream.goal, stream.asked = max(stream.goal, end), call
            answers.append((want, before, stream, first, end))
        for stream in self.leaving:
            stream.heirs = stream.heirs or [heir for *_, heir, _, _ in answers]

        def read():
            if all(stream.reaches(end) and all(side.token is not None for side in before) for _, before, stream, _, end in answers):
                return [[*(side.token for side in before), *stream.chosen(first, end)] if want else [] for want, before, stream, first, end in answers]
            self.look_aside()
            self.turn()

        return read

    def told_by(self, stream, history):
        if LATER[0] not in history:
            return history
        first = history.index(LATER[0])
        while not stream.reaches(len(history) - 1):
            self.turn()
        return history[:first] + stream.chosen(first, len(history) - 1)

    def hold(self, texts):
        self.moved = {sequence for sequence, source, keep, _ in texts if keep and source != sequence}
        for sequence, _, _, length in texts:
            if not length:
                self.end(sequence)

    def look_aside(self):
        if self.aside:
            stream, side = self.live.get(ASIDE), self.aside[0]
            if stream and stream.told:
                side.token = stream.told[0]
                self.aside.popleft()
                self.end(ASIDE)
            if self.aside and ASIDE not in self.live:
                self.begin(ASIDE, self.aside[0].text, len(self.aside[0].text))


def shared(settings, cache, most, beyond):
    model, longest = settings.model_config, settings.model_config.max_model_len
    step = max(group.block_size for group in cache.kv_cache_groups)

    def blocks(steps):
        model.max_model_len = steps * step + beyond
        return sum(group.max_allocated_blocks_per_request(settings) for group in cache.kv_cache_groups)

    try:
        needed = [blocks(steps) for steps in range(1, max(2, -(-longest // step)) + 1)]
    finally:
        model.max_model_len = longest
    each = max(1, needed[-1] - needed[-2])
    fixed = max(taken - each * steps for steps, taken in enumerate(needed, 1))
    whole = (cache.num_blocks - 1 - fixed * (most + 1)) // each * step
    if whole < longest - 1:
        raise ValueError(f"the cache has {cache.num_blocks} blocks: {most} texts take {fixed} each before their tokens, and what is left holds {max(0, whole)} tokens, but one text may have {longest - 1}")
    print(f"texts share {whole} tokens in steps of {step}, and each takes {fixed} of {cache.num_blocks} blocks beside its tokens", flush=True)
    return whole, step


def open(config, limits, budget):
    most, length, vocabulary = limits
    ours = dict(model=config["model"], dtype=config["dtype"], max_model_len=length + 1, max_num_seqs=2 * most + 1, max_num_batched_tokens=budget)
    settings = EngineArgs(**dict(enable_prefix_caching=True, **config.get("engine", {})) | ours).create_engine_config()
    if settings.model_config.get_vocab_size() < vocabulary:
        raise ValueError(f"the model has {settings.model_config.get_vocab_size()} tokens and the worker expects {vocabulary}")
    engine = EngineCore(settings, Executor.get_class(settings), collect_stats=False)
    atexit.register(engine.shutdown)
    guesses = settings.num_speculative_tokens or 0
    bank = config.get("bank", 2 * guesses)
    streams = Streams(engine, length, bank, config.get("counts"))
    whole, step = shared(settings, engine.scheduler.kv_cache_config, most, bank + 2 * (guesses + 1))
    return streams.forward, 1, [], None, (whole, step, None, streams.hold)
