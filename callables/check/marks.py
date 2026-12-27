import contextlib
import io
import random
import sys
from array import array
from os.path import abspath, dirname
from types import ModuleType
from types import SimpleNamespace as Made

here = dirname(abspath(__file__))
sys.path.insert(0, f"{here}/../process")
import serve

COUNT, LENGTH, VOCABULARY, PLACES, STEPS = 4, 48, 1000, 3, 250


class Schemas:
    share, dice, count = 0, random.Random(5), 0

    def __init__(self, *_):
        pass

    def begin(self, sequence, given, history, tokens):
        return ("grammar", Made(begins=0)) if "response_format" in given else None

    def mask(self, rows, others=False):
        late = {sequence: False for sequence, *_ in rows if self.dice.random() < self.share}
        Schemas.count += len(late)
        return "bits", {sequence: at for at, (sequence, *_) in enumerate(rows)}, late


sys.modules["schemas"] = ModuleType("schemas")
vars(sys.modules["schemas"]).update(Schemas=Schemas, UNUSABLE=object(), MENU={"response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}})
HELD = [5, 2, *b"{}"]


def play(seed, file, faults, enough=10**9, slow=0):
    dice, told, seen = random.Random(seed), [], [0, 0, 0]
    Schemas.share = slow
    model = serve.Model(f"{here}/engine.py", 1)
    model.open([COUNT, LENGTH, VOCABULARY], 256, {"file": file, "blocks": 200, "store": 1, "places": PLACES, "store_bytes": 60, "head": 3, "faults": faults, "enough": enough, "late": 2, "schemas": slow > 0})
    lines = serve.Sequences(model.forward, (COUNT, LENGTH, VOCABULARY), 256, lambda raised, words: told.append((raised, list(words))), *model.stores)
    wanted = []

    def read():
        while told:
            (raised, words), count = told.pop(0), wanted.pop(0)
            assert not raised, "a call fails"
            report = words[count:]
            seen[0] += count
            seen[2] += words[:count].count(serve.AGAIN)
            assert serve.FAILED not in words[:count] or slow
            while report:
                kind, query, _, size, good, *report = report
                assert words[query] < serve.AGAIN, "an entry that is not ready has guesses"
                assert kind == 5 and size == 1
                seen[1] += 1
                assert good, "guesses from a drafter that lacks a part of the text"

    for _ in range(STEPS):
        entries, notes, late = [], [], []
        names = dice.sample(range(COUNT), dice.choice([1, 1, 2, 3]))
        if dice.random() < 0.3:
            notes += [1, 0, dice.randrange(COUNT), 1, dice.randrange(PLACES)]
        for at, name in enumerate(names):
            source = dice.choice([name, name, name, dice.randrange(COUNT)])
            size = len(lines.texts.get(source, serve.EMPTY).tokens)
            keep = dice.choice([size, size, size, dice.randint(0, size), 0])
            tokens = [serve.LATER + keep] if keep == size and keep and dice.random() < 0.6 else [dice.randrange(VOCABULARY) for _ in range(dice.randint(1, 9))]
            if keep + len(tokens) > LENGTH:
                keep, tokens = 0, [1, 2, 3]
            if lines.shelf and dice.random() < 0.3:
                spot, text = dice.choice([(spot, stored.tokens) for spot, stored in lines.shelf.items()])
                source, keep, tokens = name, 0, [*(token for token in text if token >= 0), 7][:LENGTH]
                late += [2, at, *spot]
            entries += [name, source, keep, len(tokens), 0, 1, *tokens]
            if dice.random() < 0.2:
                late += [dice.choice([2, 3]), at, 1, dice.randrange(PLACES)]
        wanted.append(len(names))
        lines.step(0, array("I", [*entries, serve.FAILED, *[word for name in names for word in ([len(HELD), *HELD] if slow and name % 2 else [0])], *notes, *late]))
        dice.random() < 0.3 and lines.finish()
        read()
    lines.finish()
    read()
    return seen


file = abspath(sys.argv[1] if sys.argv[1:] else f"{here}/../vllm/model.py")
errors, all_told, both = io.StringIO(), [0, 0, 0], [0, 0, 0]
with contextlib.redirect_stderr(errors):
    for seed in range(30):
        all_told = [a + b for a, b in zip(all_told, play(seed, file, random.Random(seed).sample(range(2, STEPS), 9)))]
    assert "not called any more" not in errors.getvalue()
    whole = play(99, file, [])
    for seed in range(30):
        both = [a + b for a, b in zip(both, play(seed, file, random.Random(seed).sample(range(2, STEPS), 9), slow=0.3))]
    off = [play(seed, file, [5, 6, 7], 9)[1] for seed in range(20)]
assert whole[0] == whole[1], "a drafter that never fails leaves answers without guesses"
assert 0 < all_told[1] < all_told[0], all_told
assert errors.getvalue().count("not called any more") == 20 and max(off) < 30, "a drafter that always fails is called again and again"
assert Schemas.count > 500 and both[2] > Schemas.count and 0 < both[1] < both[0] - both[2], both
print(f"ok   {both[1]} of {both[0]} answers have guesses beside {both[2]} that are not ready, because {Schemas.count} masks came late")
print(f"ok   {all_told[1]} of {all_told[0]} answers have guesses, all from a drafter that knows the whole text, and one that always fails is switched off")
