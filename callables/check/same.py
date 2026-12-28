import atexit
import contextlib
import io
import json
import os
import random
import subprocess
import sys
import tempfile
import time
from array import array
from itertools import count
from os.path import abspath, dirname, isdir, isfile
from types import ModuleType

HERE = dirname(abspath(__file__))
COUNT, LENGTH, VOCABULARY = 5, 48, 97
STORE, POOL = {"places": 4, "store_bytes": 60}, {"share": True, "blocks": 70}
ADAPTERS = {"adapters": {"poet": "a", "cook": "b"}, "base": "base", "dtype": "torch.bfloat16"}
OPTIONS = {
    "nothing": {}, "a store": STORE, "a guesser": {"head": 3}, "a guesser and a store": {"head": 3, **STORE}, "a guesser that fails": {"head": 3, "faults": [4, 9, 10, 11]}, "a full store": {**STORE, "store_bytes": 6}, "shared memory": POOL, "shared memory in parts": {**POOL, "rows": 2}, "schemas": {"schemas": True},
    "schemas and a guesser": {"schemas": True, "head": 3}, "schemas and a store": {"schemas": True, **STORE}, "schemas in shared memory": {"schemas": True, **POOL}, "adapters": ADAPTERS, "adapters in shared memory": {**ADAPTERS, **POOL}, "the model's own settings": {"defaults": "model", "own": {"temperature": 0.6, "top_k": 20, "repetition_penalty": 1.1}},
    "early passes": {"early_room": 3}, "all that goes together": {**POOL, "rows": 3, **STORE, **ADAPTERS, "schemas": True, "defaults": "model"},
}
FORMATS = [b"", b"", b"{}", b"{}", b"[1]", b"[1]", b"bad", b"soon"]


def compare(old, new, seeds):
    with tempfile.TemporaryDirectory() as work:
        if not isdir(old):
            packed = subprocess.run(["git", "-C", f"{HERE}/../..", "archive", "--format=tar", f"{old}:callables"], check=True, capture_output=True).stdout
            os.mkdir(f"{work}/old")
            subprocess.run(["tar", "x", "-C", f"{work}/old"], input=packed, check=True)
            old = f"{work}/old"
        told = {}
        for name, root in (("old", old), ("new", new)):
            subprocess.run([sys.executable, abspath(__file__), "--trace", abspath(root), f"{work}/{name}.trace", str(seeds)], check=True, env={**os.environ, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"})
            with open(f"{work}/{name}.trace") as file:
                told[name] = file.read().splitlines()
    for at, (one, other) in enumerate(zip(told["old"], told["new"])):
        if one != other:
            where = next(line for line in reversed(told["old"][: at + 1]) if line.startswith("PLAY"))
            sys.exit(f"FAIL {where[5:]}, line {at} is another one:\n  before: {one[:600]}\n  now:    {other[:600]}")
    if len(told["old"]) != len(told["new"]):
        sys.exit(f"FAIL one does {len(told['old'])} things and the other {len(told['new'])}")
    counts = {kind: sum(line.startswith(kind) for line in told["old"]) for kind in ("launch", "choose", "transfer", "early", "release", "raised", "says")}
    if min(counts.values()) < 5 * seeds:
        sys.exit(f"FAIL too little happened: {counts}")
    print(f"ok   both do the same with each of {len(OPTIONS)} options: {json.dumps(counts)}")


def trace(root, path, seeds):
    sys.path[:0] = [f"{root}/vllm", f"{root}/process", HERE]
    import engine
    import serve

    events, plan = [], {"on": False}

    def note(*what):
        plan["on"] and events.append(" ".join(what[:1] + tuple(map(repr, what[1:]))))

    def flat(output):
        cached = output.scheduled_cached_reqs
        fresh = [(new.req_id, new.block_ids, new.prompt_token_ids, new.prefill_token_ids, new.num_computed_tokens, sorted(new.sampling_params.items()), new.lora_request) for new in output.scheduled_new_reqs]
        return sorted(output.finished_req_ids), fresh, cached and (cached.req_ids, cached.new_block_ids), [tuple(pair) for pair in output.kv_cache_block_copies], sorted(output.num_scheduled_tokens.items()), output.total_num_scheduled_tokens, sorted(getattr(output, "scheduled_spec_decode_tokens", {}).items())

    def fails(where):
        if plan["on"] and plan["fault"] == where:
            plan["fault"] = None
            raise RuntimeError(f"planted: {where}")

    class Engine(engine.Engine):
        waiting = None

        def shelve(self, room):
            note("shelve", room)
            return super().shelve(room)

        def transfer(self, back, sources, targets):
            note("transfer", back, sources, targets)
            fails("transfer")
            super().transfer(back, sources, targets)

        def add_lora(self, request):
            note("adapter", request)
            return True

        def missing(self):
            return []

        def gated(self, rows):
            note("gated", rows)

        def watched(self):
            return not (plan["on"] and plan["step"] > 80)

        def freed(self):
            return 0

        def shut(self):
            pass

        def launch(self, output, updates, changes, wants, vocabulary, plain, turn, held, masks, early=False, most=None):
            note("early" if early else "launch", flat(output), updates, sorted((name, sorted(own.items())) for name, own in changes.items()), sorted(wants.items()), vocabulary, plain, turn, held, masks, most)
            fails("early" if early else "launch")
            if early:
                cached = output.scheduled_cached_reqs
                for name, more in zip(cached.req_ids, cached.new_block_ids):
                    self.known[name] += more[0] if more else []
                self.waiting = turn, dict(wants)
                return
            super().launch(output, updates, changes, wants, vocabulary, plain, turn, held, masks, early, most)
            self.calls[turn][0] = plan.get("late", 0)

        def release(self, fills):
            note("release", fills)
            if self.waiting is None:
                return False
            (turn, wants), self.waiting = self.waiting, None
            if fills is None or plan["dice"].random() < 0.2:
                return False
            answers = {}
            for name, start, tokens in fills:
                spots = [(block, n) for block in self.known[name] for n in range(engine.SIZE)]
                self.cells.update(zip(spots[start:], tokens))
                text = [self.cells.get(spot) for spot in spots[: start + len(tokens)]]
                answers[name] = [hash(tuple(text[:end])) % self.vocabulary for end in range(start + 1, len(text) + 1)]
                self.last[name] = answers[name][-1]
                answers[name] += [0] * (wants[name] - len(tokens))
            self.calls[turn] = [plan.get("late", 0), answers, None]
            return True

        def choose(self, bits, firsts):
            note("choose", bits, sorted(firsts.items()))
            self.open = None
            fails("choose")

        def look(self, turn):
            got = super().look(turn)
            got and fails("look")
            return got

    class Bare:
        def __init__(self, guesses):
            self.guesses = guesses

        def judge(self, answer):
            return None if answer is None or answer[: len(self.guesses)] == self.guesses else answer

    class Schemas:
        def __init__(self, *_):
            pass

        def begin(self, sequence, given, history, tokens):
            value = given.get("response_format")
            note("begin", sequence, value, len(history), len(tokens))
            if value is None or not plan["on"]:
                return None if value is None else ("grammar", Schemas.at(0))
            if value == b"bad":
                return UNUSABLE
            return False if value == b"soon" and plan["step"] % 40 < 25 else (len(value), Schemas.at(json.loads(given["reply_begins"])["from"]))

        @staticmethod
        def at(place):
            return type("Request", (), {"begins": place})()

        def mask(self, rows, others):
            verdicts = {}
            for sequence, (size, _), start, tokens, want in rows if plan["on"] else ():
                kind = hash((size, *tokens)) % 12
                if kind < 2:
                    verdicts[sequence] = [False, None][kind]
                elif kind < 4 and want > 1:
                    verdicts[sequence] = Bare(tokens[len(tokens) - want + 1 :][: hash((7, *tokens)) % want])
            return [(sequence, size, start, tokens, want) for sequence, (size, _), start, tokens, want in rows] + [others], {sequence: at for at, (sequence, *_) in enumerate(rows)}, verdicts

    UNUSABLE = object()
    engine.Engine = Engine
    engine.put("schemas", MENU={"response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}, UNUSABLE=UNUSABLE, Schemas=Schemas)
    engine.put("vllm.lora.request", LoRARequest=lambda name, number, path: (name, number, path))
    engine.put("gate", widen=lambda: None)
    if isfile(f"{root}/vllm/adapters.py"):
        import adapters

        adapters.layers = lambda path: ({"q_proj"}, 8, None)
    atexit.register, ticks = lambda work, *_: work, count()
    time.monotonic = lambda: next(ticks) / 1000

    def play(name, config, seed):
        dice = random.Random(seed)
        plan.update(on=False, fault=None, step=0, late=0, dice=random.Random(seed))
        events.append(f"PLAY {name}, round {seed}")
        told = []
        budget = 11 if seed % 2 else 256
        try:
            forward, modes, *stores = engine.open({"file": f"{root}/vllm/model.py", "blocks": 200, "store": 1, "late": 0, **config}, [COUNT, LENGTH, VOCABULARY], budget)
        except Exception as error:
            return events.append(f"refuses {type(error).__name__}: {error}")
        plan["on"], menu = True, list(forward.__globals__["MENU"])
        kinds = {"kinds": serve.compared(forward.__globals__["MENU"])} if hasattr(serve, "compared") else {}
        lines = serve.Sequences(forward, (COUNT, LENGTH, VOCABULARY), budget, lambda raised, words: told.append((raised, list(words))), *stores, **kinds)
        texts, chosen, wished, sent, broken = {n: [] for n in range(COUNT)}, {n: {} for n in range(COUNT)}, {}, [], False

        def hear():
            while told:
                raised, words = told.pop(0)
                note("raised" if raised else "answers", words)
                for cell in sent.pop(0):
                    cell[0] = words.pop(0) if words and not raised else serve.FAILED

        def wishes(sequence, length):
            if sequence in wished and dice.random() < 0.8:
                return wished[sequence]
            own = {"temperature": dice.choice([None, None, b"0", b"0.7", b"9"]), "seed": dice.choice([None, b"5"]), "model": dice.choice([None, b'"base"', b'"poet"', b'"cook"'])}
            form = dice.choice(FORMATS)
            own.update(response_format=form or None, reply_begins=form and json.dumps({"from": dice.randrange(length + 1)}).encode() or None)
            wished[sequence] = [word for place, setting in enumerate(menu) if own.get(setting) is not None for word in (place, len(own[setting]), *own[setting])]
            return wished[sequence]

        for step in range(90):
            plan.update(step=step, late=dice.choice([0, 1, 3]))
            entries, words, notes, places, given = [], [], [], [], []
            if broken or config.get("share") and dice.random() < 0.15:
                given = list(range(COUNT)) if broken else [dice.randrange(COUNT)]
                for sequence in given:
                    texts[sequence], chosen[sequence] = [], {}
                broken = False
            before = {n: (list(texts[n]), dict(chosen[n])) for n in texts}
            for sequence in dice.sample([n for n in range(COUNT) if n not in given] or range(COUNT), dice.randrange(1, max(2, COUNT - len(given)))):
                if sequence in given:
                    continue
                source = sequence if dice.random() < 0.75 else dice.randrange(COUNT)
                text, asked = before[source]
                known = [cell[0] for cell in text]
                keep = len(text) if dice.random() < 0.8 else dice.randrange(len(text) + 1)
                if not text or len(text) > LENGTH - 14 or dice.random() < 0.1:
                    keep, cells = 0, [[dice.randrange(VOCABULARY)] for _ in range(dice.randrange(1, 13))]
                elif None not in known and max(known) >= VOCABULARY or None not in known and dice.random() < 0.1:
                    source, keep, cells = sequence, 0, [[token] for token in known if token < VOCABULARY] + [[dice.randrange(VOCABULARY)]]
                elif keep in asked and dice.random() < 0.6:
                    cells = [asked[keep]]
                    words += [sequence, source, keep, 1, 0, 1, serve.LATER + keep]
                else:
                    cells = []
                    for _ in range(dice.randrange(1, 5)):
                        real = None not in known and dice.random() < 0.7
                        cells.append([hash(tuple(known[:keep] + [cell[0] for cell in cells])) % VOCABULARY if real else dice.randrange(VOCABULARY)])
                want = 0 if len(cells) > 1 and dice.random() < 0.08 else dice.randrange(1, len(cells) + 1)
                if not (words[-1:] and words[-1] >= serve.LATER and words[-7:-5] == [sequence, source] and cells[0] is asked.get(keep)):
                    words += [sequence, source, keep, len(cells), 0, want, *(cell[0] for cell in cells)]
                else:
                    want = 1
                texts[sequence] = text[:keep] + cells
                end, answers = keep + len(cells), [[None] for _ in range(want)]
                chosen[sequence] = {place: cell for place, cell in asked.items() if place <= keep} | dict(zip(range(end - want + 1, end + 1), answers))
                places += answers
                entries.append(wishes(sequence, end))
                if config.get("places"):
                    query = len(given) + len(entries) - 1
                    notes += [2, query, 1, dice.randrange(4)] * (dice.random() < 0.3) + [3, query, 1, dice.randrange(4)] * (dice.random() < 0.3)
            if config.get("places") and dice.random() < 0.3:
                notes = [1, 0, dice.randrange(COUNT), 1, dice.randrange(4), *notes]
            waits = plan["fault"] == "choose" and lines.unread
            plan["fault"] = "choose" if waits else dice.choice(["launch", "look", "choose", "choose", "transfer", "early"]) if dice.random() < 0.08 else None
            fault = plan["fault"]
            sent.append(places)
            lines.step(0, array("I", [word for n in given for word in (n, n, 0, 0, 0, 0)] + words + [serve.FAILED] + [0] * len(given) + [word for own in entries for word in (len(own), *own)] + notes))
            if fault and fault != "choose" or dice.random() < 0.3:
                lines.finish()
            broken = any(raised for raised, _ in told)
            hear()
        plan["fault"] = None
        lines.finish()
        hear()
        lines.leave()

    for name, config in OPTIONS.items():
        for seed in range(seeds):
            with contextlib.redirect_stderr(io.StringIO()) as said, contextlib.redirect_stdout(said):
                play(name, config, seed)
            events.extend(f"says {line}" for line in said.getvalue().splitlines() if not line.startswith(("Traceback", "  ")))
    with open(path, "w") as file:
        file.write("\n".join(events) + "\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--trace"]:
        trace(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    elif len(sys.argv) in (2, 3, 4):
        compare(sys.argv[1], sys.argv[2] if sys.argv[2:] else f"{HERE}/..", int(sys.argv[3]) if sys.argv[3:] else 6)
    else:
        sys.exit("usage: same.py COMMIT-OR-FOLDER [FOLDER [ROUNDS]]")
