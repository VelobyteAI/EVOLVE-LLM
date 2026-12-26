import importlib.util
import os
import sys
from types import ModuleType
from types import SimpleNamespace as Made

SIZE = 4


class Engine:
    def __init__(self, settings, *_, **__):
        self.vocabulary, self.late, self.most, blocks = settings.vocabulary, settings.late, settings.most, settings.blocks
        self.scheduler = Made(kv_cache_config=Made(num_blocks=blocks, kv_cache_groups=[Made(kv_cache_spec=Made(block_size=SIZE))]))
        self.model_executor, self.shutdown = self, lambda: None
        self.trouble, self.launches = settings.trouble, 0
        self.known, self.cells, self.host, self.last, self.calls = {}, {}, {}, {}, {}
        self.heads, self.stored, self.faults, self.drafted = {}, {}, set(settings.faults), 0
        self.enough, self.open = settings.enough, None
        self.forgetful, self.failed = settings.planted == "forgetful", False

    def collective_rpc(self, work, args=()):
        return [getattr(self, work.__name__)(*args)]

    def shelve(self, room):
        return room

    def transfer(self, back, sources, targets):
        ours, theirs = (self.host, self.cells) if back else (self.cells, self.host)
        theirs.update({(new, n): ours.get((old, n)) for old, new in zip(sources, targets) for n in range(SIZE)})
        ours, theirs = (self.stored, self.heads) if back else (self.heads, self.stored)
        theirs.update({(new, n): ours.get((old, n)) for old, new in zip(sources, targets) for n in range(SIZE)})

    def drafting(self):
        return True

    def launch(self, output, updates, changes, wants, vocabulary, plain, turn, held, masks, early=False, most=None):
        if self.forgetful and self.failed:
            output.finished_req_ids = set()
        self.failed = True
        assert self.open is None, "a pass begins before the choice of the one before is made"
        self.launches, self.open = self.launches + 1, turn if masks is None else None
        troubled = self.trouble and self.launches > 9 and self.launches % self.trouble == 0
        halfway = troubled and self.launches // self.trouble % 2
        if troubled and not halfway:
            raise RuntimeError("trouble before vLLM")
        self.cells.update({(new, n): self.cells.get((old, n)) for old, new in output.kv_cache_block_copies for n in range(SIZE)})
        self.heads.update({(new, n): self.heads.get((old, n)) for old, new in output.kv_cache_block_copies for n in range(SIZE)})
        for name in output.finished_req_ids:
            self.known.pop(name, None)
        tokens = {name: (start, [self.last[name]] if new == [-1] else new) for name, start, new in updates}
        for new in output.scheduled_new_reqs:
            self.known.pop(new.req_id, None)
            assert len(self.known) < self.most, "more names than vLLM has room for"
            self.known[new.req_id] = list(new.block_ids[0])
            if halfway:
                raise RuntimeError("trouble halfway through vLLM")
            tokens[new.req_id] = new.num_computed_tokens, new.prompt_token_ids[new.num_computed_tokens :]
        cached = output.scheduled_cached_reqs
        for name, more in zip(cached.req_ids, cached.new_block_ids) if cached else ():
            self.known[name] += more[0] if more else []
        if halfway:
            raise RuntimeError("trouble halfway through vLLM")
        spots = {name: [(block, n) for block in self.known[name] for n in range(SIZE)] for name in tokens}
        for name, (start, new) in tokens.items():
            assert len(new) == output.num_scheduled_tokens[name] and start + len(new) <= len(spots[name]), "tokens without a place"
            self.cells.update(zip(spots[name][start:], new))
        self.drafted += most is not None
        assert self.drafted <= self.enough, "a drafter that always fails is called again"
        works = most is not None and self.drafted not in self.faults
        for name, (start, new) in tokens.items():
            self.heads.update(dict.fromkeys(spots[name][start : start + len(new)], works))
        guesses = {name: [0, int(all(self.heads.get(spot) for spot in spots[name][: start + len(new)]))] for name, (start, new) in tokens.items()} if works else None
        answers = {}
        for name, (start, new) in tokens.items():
            text, want = [self.cells.get(spot) for spot in spots[name][: start + len(new)]], max(1, wants[name])
            chosen = [hash(tuple(text[: end + 1])) % self.vocabulary for end in range(len(text) - want, len(text))]
            self.last[name], answers[name] = chosen[-1], chosen[: wants[name]]
        self.calls[turn], self.failed = [self.late, answers, guesses], False

    def choose(self, bits, firsts):
        self.open = None

    def look(self, turn):
        assert self.open != turn, "answers are read before their choice is made"
        call = self.calls[turn]
        call[0] -= 1
        return tuple(call[1:]) if call[0] < 0 else None


def put(name, **values):
    parts = name.split(".")
    for n in range(1, len(parts) + 1):
        sys.modules.setdefault(".".join(parts[:n]), ModuleType(".".join(parts[:n])))
    vars(sys.modules[name]).update(values)


class Params(dict):
    __getattr__ = dict.__getitem__


def misplaced(forward):
    def planted(*call):
        def read():
            answers = given()
            read.guesses = {row: (place + 1, tokens) for row, (place, tokens) in getattr(given, "guesses", {}).items()}
            return answers

        given = forward(*call)
        return read if callable(given) else given

    return planted


def open(config, limits, budget):
    global SIZE
    SIZE = config.get("size", SIZE)
    settings = Made(parallel_config=Made(world_size=1, world_size_across_dp=1, tensor_parallel_size=1), num_speculative_tokens=config.get("head", 0), speculative_config=Made(draft_model_config=Made()) if config.get("head") else None, model_config=Made(dtype=config.get("dtype"), get_diff_sampling_param=lambda: config.get("own", {})), faults=config.get("faults", ()), enough=config.get("enough", 10**9), vocabulary=limits[2], late=config.get("late", 3), blocks=config["blocks"], trouble=config.get("trouble", 0), planted=config.get("planted"),
                    compilation_config=Made(cudagraph_mode=Made(name="FULL") if config.get("early_room") else None, max_prefill_cudagraph_capture_tokens=512 if config.get("early_room") else 0, max_cudagraph_capture_size=0, prefill_cudagraph_capture_token_sizes=None))
    put("vllm.engine.arg_utils", EngineArgs=lambda **given: Made(create_engine_config=lambda: Made(**vars(settings), most=given["max_num_seqs"])))
    put("vllm.sampling_params", SamplingParams=Params)
    put("vllm.utils.torch_utils", async_tensor_h2d=None)
    put("vllm.v1.core.kv_cache_utils", KVCacheBlockCopy=lambda *pair: pair)
    empty = dict(finished_req_ids=(), scheduled_new_reqs=(), scheduled_cached_reqs=None, kv_cache_block_copies=())
    put("vllm.v1.core.sched.output", CachedRequestData=lambda ids, _, blocks, *__: Made(req_ids=ids, new_block_ids=blocks), NewRequestData=Made, SchedulerOutput=Made(make_empty=lambda: Made(**empty)))
    put("vllm.v1.engine.core", EngineCore=Engine)
    put("vllm.v1.executor.abstract", Executor=Made(get_class=lambda _: None))
    put("vllm.v1.kv_cache_interface", is_full_attention_spec=lambda _: True)
    sys.path.append(os.path.dirname(os.path.abspath(config["file"])))
    spec = importlib.util.spec_from_file_location("callable", config["file"])
    model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(model)
    model.suits = model.whole = lambda *_: None
    forward, *rest = model.open({**config, "model": "", "dtype": ""}, limits, budget)
    return misplaced(forward) if config.get("planted") == "misplaced" else forward, *rest
