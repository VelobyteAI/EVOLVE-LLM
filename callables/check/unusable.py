import json
import random
import sys
from array import array
from os.path import abspath, dirname

here = dirname(abspath(__file__))
sys.path[:0] = [here, f"{here}/../vllm", f"{here}/../process"]
import engine
import serve

COUNT, LENGTH, VOCABULARY, FAILED, LATER = 6, 64, 1000, serve.FAILED, serve.LATER
MENU = {"response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}
UNUSABLE, BAD, tally = object(), [5, 3, *b"bad"], {"left out": 0, "whole passes": 0, "rested": 0, "guesses": 0}
file = sys.argv[1] if len(sys.argv) > 1 else f"{here}/../vllm/model.py"


class Schemas:
    def __init__(self, *_):
        pass

    def begin(self, sequence, given, history, tokens):
        return UNUSABLE if given.get("response_format") == b"bad" else None


class Engine(engine.Engine):
    bad, share, most_copies = (), False, 0

    def launch(self, output, updates, *rest):
        names = {name for name, *_ in updates} | {new.req_id for new in output.scheduled_new_reqs}
        assert names, "a pass without a row is launched"
        assert not names & self.bad, "a row whose schema cannot be used is computed"
        assert not self.share or len(output.kv_cache_block_copies) <= self.most_copies, "copies for rows that were left out are made later"
        super().launch(output, updates, *rest)


def play(config, seed):
    sys.modules["schemas"] = engine.ModuleType("schemas")
    vars(sys.modules["schemas"]).update(MENU=MENU, UNUSABLE=UNUSABLE, Schemas=Schemas)
    engine.Engine = Engine
    Engine.bad, Engine.share, Engine.most_copies = set(), config.get("share"), COUNT
    computation, _, *stores = engine.open({"file": file, "blocks": 98 if config.get("share") else 200, "schemas": True, "late": 2, **config}, [COUNT, LENGTH, VOCABULARY], 128)

    def forward(mode, moves, rows):
        Engine.bad = {str(sequence) for sequence, *_, want, settings in rows if settings == BAD and want}
        tally["left out"] += len(Engine.bad)
        call = computation(mode, moves, rows)
        tally["whole passes"] += not callable(call)
        return call

    dice, told, sent = random.Random(seed), [], []
    lines = serve.Sequences(forward, (COUNT, LENGTH, VOCABULARY), 128, lambda raised, answers: told.append((raised, list(answers))), *stores)
    lengths, asked = dict.fromkeys(range(COUNT), 0), {}
    for _ in range(300):
        entries, before, answered = [], dict(lengths), dict(asked)
        for sequence in dice.sample(range(COUNT), dice.randrange(1, 5)):
            source = sequence if dice.random() < 0.6 else dice.randrange(COUNT)
            full = before[source]
            keep = full if dice.random() < 0.7 else dice.randrange(full + 1)
            keep = 0 if dice.random() < 0.15 or keep > LENGTH - 9 else keep
            tokens = [LATER + keep] if keep and keep in answered.get(source, ()) and dice.random() < 0.6 else [dice.randrange(VOCABULARY) for _ in range(dice.randrange(1, 9))]
            want = dice.randrange(1, len(tokens) + 1)
            entries.append((sequence, source, keep, tokens, want, BAD if dice.random() < 0.2 else []))
            lengths[sequence] = keep + len(tokens)
            asked[sequence] = {place for place in answered.get(source, ()) if place <= keep} | set(range(lengths[sequence] - want + 1, lengths[sequence] + 1))
        sent.append(entries)
        Engine.most_copies = sum(keep > 0 for _, _, keep, *_ in entries)
        lines.step(0, array("I", [word for sequence, source, keep, tokens, want, _ in entries for word in (sequence, source, keep, len(tokens), 0, want, *tokens)] + [FAILED] + [word for *_, own in entries for word in (len(own), *own)]))
        dice.random() < 0.3 and lines.finish()
    lines.finish()
    lines.leave()
    assert len(told) == len(sent)
    texts, chosen, shaky = {n: [] for n in range(COUNT)}, {n: {} for n in range(COUNT)}, set()
    for number, (entries, (raised, answers)) in enumerate(zip(sent, told)):
        assert not raised, f"call {number} fails as a whole"
        news, ends = {}, []
        for sequence, source, keep, tokens, want, own in entries:
            got, answers = answers[:want], answers[want:]
            rests = source in shaky and keep
            ends.append(None if got[0] == FAILED else keep + len(tokens) + 1)
            first = chosen[source].get(keep) if tokens[0] >= LATER else tokens[0]
            if own == BAD or first in (None, FAILED):
                assert got == [FAILED] * want, f"call {number}: an entry that cannot be answered answers {got}"
                text, right = (texts[source][:keep] if first is not None else []) + ([0] * len(tokens)), {}
                news[sequence] = text, right, True
                continue
            text = texts[source][:keep] + [first, *tokens[1:]]
            right = [hash(tuple(text[:end])) % VOCABULARY for end in range(len(text) - want + 1, len(text) + 1)]
            assert got == right or rests and got == [FAILED] * want, f"call {number}: {(sequence, source, keep, tokens, want)} answers {got}, and right is {right}"
            tally["rested"] += bool(rests)
            news[sequence] = text, {**{place: answer for place, answer in chosen[source].items() if place <= keep}, **dict(zip(range(len(text) - want + 1, len(text) + 1), got))}, bool(rests)
        for sequence, (text, right, bad) in news.items():
            texts[sequence], chosen[sequence] = text, right
            shaky.add(sequence) if bad else shaky.discard(sequence)
        while answers:
            kind, query, start, size, *answers = answers
            assert kind == 5 and start == ends[query], f"call {number} has guesses for the wrong entry"
            answers, tally["guesses"] = answers[size:], tally["guesses"] + 1


for config in ({}, {"share": True}, {"share": True, "rows": 3}, {"head": 3, "late": 0}):
    for seed in range(12):
        play(config, seed)
assert min(tally.values()) > 20, tally
print(f"ok   rows whose schema cannot be used are not computed, and no text that rests on one is wrong: {json.dumps(tally)}")
