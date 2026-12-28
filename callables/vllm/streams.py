import atexit
from collections import deque
from contextlib import contextmanager
from itertools import count, repeat
from time import monotonic

from vllm.engine.arg_utils import EngineArgs
from vllm.sampling_params import SamplingParams
from vllm.v1.engine import EngineCoreRequest
from vllm.v1.engine.core import EngineCore
from vllm.v1.executor.abstract import Executor

from call import Call
from counts import Counts
from memory import Memory, shared
from shelf import Shelf
from stream import LATER, Side, Stream
from turns import Rounds

DRAWS = True
ASIDE = -1
BROKEN = "the model has no finite answer"
KEPT = 64


class Streams:
    def __init__(self, engine, length, bank, counts=None, again=False, host_bytes=0, running=None, rounds=None):
        self.engine, self.length, self.bank, self.counts, self.most, self.again = engine, length, bank, counts or Counts(), 0, again
        self.live, self.names, self.calls, self.numbers, self.idle, self.aside, self.moved, self.leaving, self.open = {}, {}, count(1), count(), 0, deque(), set(), [], []
        self.memory, self.rounds, self.seats = Memory(engine, host_bytes), rounds, min(running or engine.scheduler.max_num_running_reqs, engine.scheduler.max_num_running_reqs)
        self.shelf = Shelf(self.memory)
        self.counted = dict(texts=0, prompt=0, cached=0, chosen=0, rounds=0, given_up=0, given_back=0, held_back=0, rested=0, woken=0, laid_down=0, saved=0, recalled=0, read_anew=0, back=0, reread=0, reread_tokens=0, gave_way=0, free_least=self.memory.free())

    def begin(self, sequence, text, goal):
        self.leave(sequence)
        if min(text) < 0:
            raise ValueError("a text goes on from a choice that nobody knows any more")
        name = str(next(self.numbers))
        told = SamplingParams(temperature=0.0, max_tokens=self.length + 1 - len(text), ignore_eos=True, detokenize=False)
        asked = EngineCoreRequest(request_id=name, prompt_token_ids=text, mm_features=None, sampling_params=told, pooling_params=None,
                                  arrival_time=0.0, lora_request=None, cache_salt=None, data_parallel_rank=None)
        request, wave = self.engine.preprocess_add_request(asked)
        stream = Stream(request, len(text), goal, wave)
        self.memory.inherit(stream, [*self.names.values(), *self.shelf.resting(self.names)])
        self.counted["recalled"] += bool(stream.held)
        stream.hopes, stream.reached = min((state.tokens for state in stream.held.values()), default=0), self.memory.reached(request)
        self.live[sequence] = self.names[name] = stream
        self.admit()
        return stream

    def admit(self):
        ahead = 0
        for stream, absent, needs in self.waiting():
            if stream.wave is not None and (not absent or not ahead or ahead + needs <= self.memory.free()) and self.memory.bring(stream):
                self.engine.add_request(stream.request, stream.wave)
                stream.wave = None
            ahead += needs

    def waiting(self):
        seats = self.seats - sum(stream.wave is None and stream.rests is None for stream in self.names.values())
        for stream in [stream for stream in self.names.values() if stream.waits()]:
            if stream.wave is None or seats > 0:
                seats -= stream.wave is not None
                absent = 0 if stream.wave is None else len(self.memory.absent(stream))
                yield stream, absent, absent + self.memory.needs(stream.request, stream.hopes)

    def reading(self, sequence, history, tokens):
        here = self.live.get(sequence)
        if not self.again or here and (len(history) >= here.start or here.reads(history, tokens)):
            return None
        for stream in [*self.live.values(), *self.leaving]:
            if stream.early and not stream.untold and stream.reads(history, tokens):
                self.live = {place: one for place, one in self.live.items() if one is not stream}
                self.leaving = [one for one in self.leaving if one is not stream]
                self.leave(sequence)
                self.live[sequence] = stream
                return stream

    def leave(self, sequence):
        if stream := self.live.pop(sequence, None):
            self.leaving.append(stream)

    def end(self, sequence):
        self.leave(sequence)
        self.part()

    def part(self, at_once=False):
        gone = [stream for stream in self.leaving if (stream.reaches(stream.goal) or not stream.untold) and (at_once or not stream.early)]
        self.leaving = [stream for stream in self.leaving if stream not in gone]
        for stream in gone:
            self.shelf.stay(stream)
        self.engine.abort_requests([stream.request.request_id for stream in gone])
        for stream in gone:
            del self.names[stream.request.request_id]
            self.memory.leave(reversed(stream.rests or []))
            self.shelf.leave(stream)
        return gone

    def carry(self, source, target, length):
        stream = self.live.get(source[1]) if length else None
        whole = stream is not None and not stream.broken
        self.counted["saved"] += whole
        self.shelf.save(target, stream if whole else None, self.names)
        return whole or not length

    carry.recalls = True

    def write(self):
        self.counts.write(self.counted | self.memory.counted | dict(free=self.memory.free(), held=self.memory.held(self.names.values())))

    def rest(self, stream):
        stream.rests = self.memory.stay(stream.request, stream.goal)
        self.engine.abort_requests([stream.request.request_id])

    def spare(self):
        idle = {sequence: stream for sequence, stream in self.live.items() if stream.reaches(stream.goal)}
        if awake := [stream for stream in idle.values() if stream.rests is None]:
            self.counted["laid_down"] += 1
            return self.rest(min(awake, key=lambda stream: stream.asked))
        self.counted["given_up"] += 1
        if holding := [stream for stream in idle.values() if stream.rests]:
            stream = min(holding, key=lambda stream: stream.asked)
            blocks, stream.rests = stream.rests, []
            return self.memory.leave(reversed(blocks))
        idle = [sequence for sequence, stream in idle.items() if not stream.untold]
        if not idle:
            raise RuntimeError("no room for another text")
        self.end(min(idle, key=lambda sequence: self.live[sequence].asked))

    def crowded(self, going):
        return self.memory.short() or len(self.memory.fitting(going)) < len(going) or self.memory.free() < sum(needs for _, _, needs in self.waiting())

    def turn(self):
        scheduler = self.engine.scheduler
        for stream in self.leaving:
            stream.early = max(0, stream.early - stream.reaches(stream.goal))
        self.memory.set_aside(self.names.values(), self.shelf.resting(self.names))
        self.admit()
        begun = [stream for stream in self.names.values() if stream.request.status.name == "RUNNING" and not stream.broken]
        going = [stream for stream in begun if len(stream.told) <= stream.goal - stream.start + self.bank * (stream not in self.leaving and not stream.over)]
        going, joining = self.rounds.choose(begun, going, self.live.get(ASIDE)) if self.rounds else (going, None)
        while self.crowded(going) and self.shelf.give_way():
            self.counted["gave_way"] += 1
            self.admit()
        fitting = self.memory.fitting(going)
        if self.rounds:
            self.rounds.plan([stream.request for stream in fitting], joining)
        else:
            scheduler.running[:] = [stream.request for stream in fitting]
        self.counted["held_back"] += len(going) - len(fitting)
        asked = bool(scheduler.waiting or going or any(stream.wave is not None for stream in self.names.values()))
        outputs, computed = self.engine.step_fn()
        self.memory.keep(self.names)
        if outputs:
            self.counts.round()
        for told in (outputs or {}).values():
            for output in told.outputs:
                stream = self.names.get(output.request_id)
                if stream and output.num_nans_in_logits:
                    stream.broken = True
                if stream and not stream.broken:
                    stream.told += output.new_token_ids
                    self.counted["chosen"] += len(output.new_token_ids)
                    if read := output.prefill_stats:
                        self.counted["texts"] += 1
                        self.counted["prompt"] += read.num_prompt_tokens
                        self.counted["cached"] += read.num_cached_tokens
                        self.counted["read_anew"] += read.num_cached_tokens < stream.hopes
                        self.counted["back"] += stream.reached > 0
                        self.counted["reread"] += read.num_cached_tokens < stream.reached
                        self.counted["reread_tokens"] += max(0, stream.reached - read.num_cached_tokens)
        self.counted["rounds"], self.counted["free_least"] = self.counted["rounds"] + bool(computed), min(self.counted["free_least"], self.memory.free())
        if self.counts.due():
            self.write()
        for stream in self.live.values():
            if stream.ended():
                self.counted["rested"] += 1
                self.rest(stream)
        self.idle = self.idle + 1 if asked and not computed and not outputs and not self.memory.wait() else 0
        if self.idle > (self.rounds.patience() if self.rounds else self.engine.batch_queue_size):
            self.idle = 0
            self.part(at_once=True) or self.spare()
        self.part(at_once=self.memory.short())

    def drop(self, called):
        self.open.remove(called)
        if self.rounds:
            self.rounds.calls.remove(called.rows)
        for _, _, stream, _, _ in called.rows:
            stream.untold -= 1

    @contextmanager
    def dropping(self, called):
        try:
            yield
        except Exception:
            self.drop(called)
            raise

    def forward(self, mode, moves, rows):
        moved, self.moved, called = self.moved | {target for _, target, _ in moves}, set(), Call(next(self.calls), self.again)
        self.open.append(called)
        if len(self.open) == 1:
            self.counts.rest()
        if self.rounds:
            self.rounds.calls.append(called.rows)
        with self.dropping(called):
            self.enter(called, rows, moved)
        answers = called.rows

        def ready():
            return called.ready(self.open)

        def read():
            if ready():
                self.drop(called)
                if any(want and (stream.broken or any(side.token is BROKEN for side in before)) for want, before, stream, _, _ in answers):
                    raise ValueError(BROKEN)
                late = called.put_off()
                for off, (_, _, stream, _, end) in zip(late, answers):
                    stream.offered, stream.early, stream.heard = len(stream.ahead(end)), KEPT * off, monotonic()
                read.guesses = {row: (end + 1, ahead) for row, (off, (_, _, stream, _, end)) in enumerate(zip(late, answers)) if not off and (ahead := stream.ahead(end))}
                return [False if off else [*(side.token for side in before), *stream.chosen(first, end)] if want else [] for off, (want, before, stream, first, end) in zip(late, answers)]
            with self.dropping(called):
                self.look_aside()
                self.turn()

        read.ready = ready
        return read

    def enter(self, called, rows, moved):
        for sequence, history, tokens, want, _, draw in rows:
            fed = len(history) + len(tokens)
            end, stream, before = fed + draw, self.reading(sequence, history, tokens) or self.live.get(sequence), []
            first = end + 1 - max(1, want)
            stream = None if stream and stream.broken and LATER[0] not in history else stream
            if stream and stream.goes_on(history, tokens):
                self.counts.asked(stream)
            if stream and (self.again or sequence not in moved) and want == 1 and stream.reads(history, tokens):
                pass
            elif not stream or sequence in moved or first < stream.start or not stream.goes_on(history, tokens) or stream.rests is not None and not stream.reaches(end):
                text = self.told_by(stream, history + tokens if tokens == LATER else history) + tokens * (tokens != LATER)
                before = [Side(text[:n], known) for n, known in zip(range(first, fed), stream.answers(text, first) if stream else repeat(None))]
                self.aside += [side for side in before if side.token is None]
                woken = stream is not None and stream.rests is not None and stream.goes_on(history, tokens)
                stream, first = self.begin(sequence, text, end), max(first, fed)
                stream.woken = woken
                self.counted["woken"] += woken
            else:
                self.most = max(self.most, len(tokens) - 1)
                stream.over = 0 < len(tokens) - 1 < min(stream.offered, self.most)
            stream.goal, stream.asked, stream.untold = max(stream.goal, end), called.number, stream.untold + 1
            called.rows.append((want, before, stream, first, end))

    def told_by(self, stream, history):
        if LATER[0] not in history:
            return history
        first = history.index(LATER[0])
        while not stream.reaches(len(history) - 1):
            self.turn()
        if stream.broken:
            raise ValueError(BROKEN)
        return history[:first] + stream.chosen(first, len(history) - 1)

    def hold(self, texts):
        self.moved = {sequence for sequence, source, keep, _ in texts if keep and source != sequence}
        for sequence, _, _, length in texts:
            if not length:
                self.counted["given_back"] += sequence in self.live
                self.end(sequence)

    def look_aside(self):
        if self.aside:
            stream, side = self.live.get(ASIDE), self.aside[0]
            if stream and (stream.told or stream.broken):
                side.token = BROKEN if stream.broken else stream.told[0]
                self.aside.popleft()
                self.end(ASIDE)
            if self.aside and ASIDE not in self.live:
                self.begin(ASIDE, self.aside[0].text, len(self.aside[0].text))


def open(config, limits, budget):
    most, length, vocabulary = limits
    piece, under = config.get("piece"), config.get("engine", {}).get("long_prefill_token_threshold")
    if None not in (piece, under) and piece != under:
        raise ValueError(f"piece is {piece}, but long_prefill_token_threshold under engine is {under}: give one of them")
    ours = dict(model=config["model"], dtype=config["dtype"], max_model_len=length + 1, max_num_seqs=2 * most + 1, max_num_batched_tokens=config.get("round", budget)) | ({} if piece is None else {"long_prefill_token_threshold": piece})
    settings = EngineArgs(**{"enable_prefix_caching": True} | config.get("engine", {}) | ours).create_engine_config()
    if settings.model_config.get_vocab_size() < vocabulary:
        raise ValueError(f"the model has {settings.model_config.get_vocab_size()} tokens and the worker expects {vocabulary}")
    engine = EngineCore(settings, Executor.get_class(settings), collect_stats=False)
    atexit.register(engine.shutdown)
    guesses, running = settings.num_speculative_tokens or 0, config.get("running")
    bank = config.get("bank", 2 * guesses)
    rounds = Rounds(engine, config.get("late", False)) if config.get("apart") else None
    places, texts = config.get("places", 0), most + config.get("places", 0)
    if places and not config.get("host_bytes"):
        raise ValueError("places needs host_bytes, the host memory for the states of resting texts")
    streams = Streams(engine, length, bank, Counts(config.get("counts"), config.get("times", False)), config.get("again", False), config.get("host_bytes", 0), running, rounds)
    aside = streams.memory.host.places * most // texts if streams.memory.host else 0
    memory = *shared(settings, engine.scheduler.kv_cache_config, most, bank + 2 * (guesses + 1), aside, running), None, streams.hold
    return streams.forward, 1, [(config["store"], places, 0)] if places else [], streams.carry, memory
