import atexit
from bisect import bisect_left
from itertools import count

from vllm.engine.arg_utils import EngineArgs
from vllm.sampling_params import SamplingParams
from vllm.v1.engine import EngineCoreRequest
from vllm.v1.engine.core import EngineCore
from vllm.v1.executor.abstract import Executor

LATER = [-1]


class Stream:
    def __init__(self, request, start, goal):
        self.request, self.start, self.goal, self.told, self.asked = request, start, goal, [], 0

    def reaches(self, end):
        return len(self.told) > end - self.start

    def goes_on(self, history, tokens):
        begun = len(history) - self.start
        return begun >= 0 and (tokens == LATER or tokens == self.told[begun : begun + len(tokens)])

    def chosen(self, first, last):
        return self.told[first - self.start : last - self.start + 1]


class Streams:
    def __init__(self, engine, most, length, bank):
        self.engine, self.most, self.length, self.bank = engine, most, length, bank
        self.live, self.names, self.calls, self.numbers, self.idle = {}, {}, count(1), count(), 0

    def begin(self, sequence, text, goal):
        self.end(sequence)
        while len(self.live) >= self.most:
            self.spare()
        name = str(next(self.numbers))
        told = SamplingParams(temperature=0.0, max_tokens=self.length + 1 - len(text), ignore_eos=True, detokenize=False)
        asked = EngineCoreRequest(request_id=name, prompt_token_ids=text, mm_features=None, sampling_params=told, pooling_params=None,
                                  arrival_time=0.0, lora_request=None, cache_salt=None, data_parallel_rank=None)
        request, wave = self.engine.preprocess_add_request(asked)
        self.engine.add_request(request, wave)
        self.live[sequence] = self.names[name] = stream = Stream(request, len(text), goal)
        return stream

    def end(self, sequence):
        if stream := self.live.pop(sequence, None):
            name = stream.request.request_id
            del self.names[name]
            self.engine.abort_requests([name])
            self.forget(stream.request.block_hashes)

    def forget(self, hashes):
        kept = max((bisect_left(range(min(len(hashes), len(held))), True, key=lambda n: hashes[n] != held[n])
                    for held in (stream.request.block_hashes for stream in self.live.values())), default=0)
        manager = self.engine.scheduler.kv_cache_manager
        for one in hashes[kept:]:
            for group in range(len(manager.coordinator.single_type_managers)):
                while found := manager.block_pool.get_cached_block(one, [group]):
                    manager.evict_blocks({block.block_id for block in found})

    def spare(self):
        idle = [sequence for sequence, stream in self.live.items() if stream.reaches(stream.goal)]
        if not idle:
            raise RuntimeError("no room for another text")
        self.end(min(idle, key=lambda sequence: self.live[sequence].asked))

    def turn(self):
        scheduler = self.engine.scheduler
        begun = [stream for stream in self.names.values() if stream.request.status.name == "RUNNING"]
        scheduler.running[:] = [stream.request for stream in begun if len(stream.told) <= stream.goal - stream.start + self.bank]
        asked = bool(scheduler.waiting or scheduler.running)
        outputs, computed = self.engine.step_fn()
        for told in (outputs or {}).values():
            for output in told.outputs:
                if output.num_nans_in_logits:
                    raise ValueError("the model has no finite answer")
                if stream := self.names.get(output.request_id):
                    stream.told += output.new_token_ids
        self.idle = self.idle + 1 if asked and not computed and not outputs else 0
        if self.idle > self.engine.batch_queue_size:
            self.idle = 0
            self.spare()

    def forward(self, mode, moves, rows):
        moved, call, answers = {target for _, target, _ in moves}, next(self.calls), []
        for sequence, history, tokens, want, *_ in rows:
            end, stream = len(history) + len(tokens), self.live.get(sequence)
            first = end + 1 - max(1, want)
            if not stream or sequence in moved or first < stream.start or not stream.goes_on(history, tokens):
                text = history + tokens
                parts = [self.begin((call, sequence, n), text[:n], n) for n in range(first, end)]
                stream = self.begin(sequence, text, end)
                spans = [(part, n, n) for part, n in zip(parts, range(first, end))] + [(stream, end, end)]
            else:
                stream.goal = max(stream.goal, end)
                spans = [(stream, first, end)]
            stream.asked = call
            answers.append((want, spans))

        def read():
            if all(stream.reaches(last) for _, spans in answers for stream, _, last in spans):
                for key in [key for key in self.live if isinstance(key, tuple) and key[0] == call]:
                    self.end(key)
                return [[token for stream, *span in spans for token in stream.chosen(*span)] if want else [] for want, spans in answers]
            self.turn()

        return read


def open(config, limits, budget):
    most, length, vocabulary = limits
    ours = dict(model=config["model"], dtype=config["dtype"], max_model_len=length + 1, max_num_seqs=most, max_num_batched_tokens=budget)
    settings = EngineArgs(**dict(enable_prefix_caching=True, **config.get("engine", {})) | ours).create_engine_config()
    if settings.model_config.get_vocab_size() < vocabulary:
        raise ValueError(f"the model has {settings.model_config.get_vocab_size()} tokens and the worker expects {vocabulary}")
    engine = EngineCore(settings, Executor.get_class(settings), collect_stats=False)
    atexit.register(engine.shutdown)
    return Streams(engine, most, length, config.get("bank", 2 * (settings.num_speculative_tokens or 0))).forward, 1
