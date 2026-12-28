import sys
import time
from array import array
from collections import deque
from os.path import abspath, dirname
from types import ModuleType
from types import SimpleNamespace as Made

here = dirname(abspath(__file__))
sys.path[:0] = [here, f"{here}/../process", f"{here}/../check"]
from engine import put

TEXTS, LENGTH, VOCABULARY, BLOCK, BUDGET, QUEUE = 6, 64, 1000, 8, 40, 2


def choice(text):
    return hash(tuple(text)) % VOCABULARY


def blocks(tokens):
    return -(-tokens // BLOCK)


class Request:
    def __init__(self, asked):
        self.request_id, self.prompt_token_ids, self.most = asked.request_id, list(asked.prompt_token_ids), asked.sampling_params["max_tokens"]
        self.cached, self.text, self.read, self.num_output_placeholder_steps, self.status, self.blocks = 0, self.prompt_token_ids[:], 0, 0, Made(name="WAITING"), 0


class Waiting(deque):
    def peek_request(self):
        return self[0]

    def prepend_requests(self, requests):
        self.extendleft(requests)

    def remove_requests(self, requests):
        kept = [request for request in self if request not in requests]
        self.clear()
        self.extend(kept)


class Engine:
    batch_queue_size = QUEUE

    def __init__(self, room, texts):
        self.room, self.batch_queue, self.slots, self.gone, self.known = room, deque(), set(), set(), {}
        self.scheduler = Made(running=[], waiting=Waiting(), max_num_running_reqs=2 * texts + 1, max_num_active_reqs=2 * texts + 1)

    def free(self):
        return self.room - sum(request.blocks for request in self.known.values())

    def preprocess_add_request(self, asked):
        return Request(asked), 0

    def add_request(self, request, wave):
        self.known[request.request_id] = request
        self.scheduler.waiting.append(request)

    def abort_requests(self, names):
        for name in names:
            if request := self.known.pop(name, None):
                self.gone.add(name)
                request.status.name, request.blocks = "FINISHED_ABORTED", 0
                self.scheduler.running[:] = [one for one in self.scheduler.running if one is not request]
                self.scheduler.waiting.remove_requests([request])

    def grow(self, request, budget):
        planned = len(request.prompt_token_ids) + request.num_output_placeholder_steps + len(request.text) - len(request.prompt_token_ids)
        size = min(budget, max(0, planned - request.read))
        more = max(0, blocks(request.read + size) - request.blocks)
        if not size or more > self.free():
            return 0
        request.blocks, request.read = request.blocks + more, request.read + size
        request.num_output_placeholder_steps += request.read == planned
        return size

    def schedule(self):
        scheduler, left, work = self.scheduler, BUDGET, []
        self.slots -= self.gone
        self.gone = set()
        for request in scheduler.running:
            if size := self.grow(request, left):
                left -= size
                work.append((request, request.read >= len(request.prompt_token_ids)))
        while scheduler.waiting and left and len(scheduler.running) < scheduler.max_num_active_reqs:
            request = scheduler.waiting[0]
            if not (size := self.grow(request, left)):
                break
            assert len(self.slots) < scheduler.max_num_running_reqs, "vLLM has no place for another text"
            self.slots.add(request.request_id)
            scheduler.running.append(scheduler.waiting.popleft())
            request.status.name, left = "RUNNING", left - size
            work.append((request, request.read >= len(request.prompt_token_ids)))
        return work

    def step_fn(self):
        work = self.schedule()
        self.batch_queue.appendleft((None, Made(total_num_scheduled_tokens=len(work)), work))
        if len(self.batch_queue) < QUEUE and work:
            return None, True
        *_, done = self.batch_queue.pop()
        outputs = []
        for request, tells in done:
            if tells and request.status.name == "RUNNING":
                first = len(request.text) == len(request.prompt_token_ids)
                request.text.append(choice(request.text))
                request.num_output_placeholder_steps -= 1
                outputs.append(Made(request_id=request.request_id, num_nans_in_logits=0, new_token_ids=request.text[-1:], prefill_stats=Made(num_prompt_tokens=len(request.prompt_token_ids), num_cached_tokens=request.cached) if first else None))
                if len(request.text) - len(request.prompt_token_ids) == request.most:
                    self.abort_requests([request.request_id])
        return {0: Made(outputs=outputs)} if outputs else None, bool(work)


class Prompt(list):
    @property
    def tokens(self):
        return len(self)


class Memory:
    def __init__(self, engine, away=0):
        self.engine, self.away, self.coming, self.counted, self.host, self.ends = engine, away, {}, {}, None, set()
        self.free, self.short = engine.free, lambda: False

    def needs(self, request, found=0):
        return max(0, blocks(max(request.read + 1, len(request.prompt_token_ids))) - request.blocks)

    def fitting(self, streams):
        return [stream for stream in streams if self.needs(stream.request) <= self.free()]

    def inherit(self, stream, others):
        self.coming[stream] = self.away
        text = stream.request.prompt_token_ids
        found = [other.held["state"] for other in others if other.held and len(other.held["state"]) < len(text) and text[: len(other.held["state"])] == other.held["state"]]
        if found:
            stream.held["state"] = Prompt(max(found, key=len))
            stream.request.cached = len(stream.held["state"])

    def reached(self, request):
        return next((end for end in range(len(request.prompt_token_ids), 0, -1) if tuple(request.prompt_token_ids[:end]) in self.ends), 0)

    def held(self, streams):
        return {}

    def absent(self, stream):
        return []

    def bring(self, stream):
        return not self.coming[stream]

    def wait(self):
        late = [stream for stream, left in self.coming.items() if left]
        self.coming.update({stream: self.coming[stream] - 1 for stream in late})
        return bool(late)

    def stay(self, request, tokens, held=None):
        self.engine.room -= blocks(tokens)
        return [blocks(tokens)]

    def keep(self, names):
        for stream in names.values():
            if len(stream.request.text) > stream.start:
                stream.held["state"] = Prompt(stream.request.prompt_token_ids)
                self.ends.add(tuple(stream.request.prompt_token_ids))

    def forget(self, stream):
        stream.held = {}

    def leave(self, sizes):
        self.engine.room += sum(sizes)

    def set_aside(self, streams, resting):
        assert all(stream.held for stream in resting if stream.told), "a text rests without its state"


put("vllm.engine.arg_utils", EngineArgs=None)
put("vllm.sampling_params", SamplingParams=lambda **given: given)
put("vllm.v1.engine", EngineCoreRequest=Made)
put("vllm.v1.engine.core", EngineCore=None)
put("vllm.v1.executor.abstract", Executor=None)
sys.modules["memory"] = ModuleType("memory")
vars(sys.modules["memory"]).update(Memory=Memory, shared=None)
import serve
import streams


def told(text, tokens, draw):
    text = text + tokens
    answers = [choice(text[: end + 1]) for end in range(len(text))]
    for _ in range(draw):
        text = [*text, answers[-1]]
        answers.append(choice(text))
    return text, answers


class Lines(serve.Sequences):
    def __init__(self, room=400, away=0, running=None, apart=False, late=False, again=False, texts=TEXTS, places=0, counts=None):
        engine, self.got = Engine(room, texts), {}
        self.ours = streams.Streams(engine, LENGTH, 2, counts, again=again, host_bytes=away, running=running, rounds=streams.Rounds(engine, late) if apart else None)
        super().__init__(self.ours.forward, (texts, LENGTH, VOCABULARY), texts * LENGTH, lambda raised, words: self.got.update({self.told: None if raised else words}), stores=[(1, places, 0)], carry=self.ours.carry, memory=(texts * LENGTH, BLOCK, None, self.ours.hold), draws=True)

    def settle(self, most):
        moved = time.monotonic()
        while len(self.open) > most:
            if self.look():
                moved = time.monotonic()
            assert time.monotonic() < moved + 10, f"no call ends any more: {self.ours.counted}"

    def close(self):
        self.settle(0)
        assert not self.ours.rounds or not self.ours.rounds.calls, "a call that is told is still carried out"
        return self.ours.counted
