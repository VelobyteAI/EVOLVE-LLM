import contextlib
import io
import random
import sys
from array import array
from os.path import abspath, dirname

here = dirname(abspath(__file__))
sys.path.insert(0, f"{here}/../process")
import serve

COUNT, LENGTH, VOCABULARY, PLACES, STEPS = 4, 48, 1000, 3, 250


def play(seed, file, faults, enough=10**9):
    dice, told, seen = random.Random(seed), [], [0, 0]
    model = serve.Model(f"{here}/engine.py", 1)
    model.open([COUNT, LENGTH, VOCABULARY], 256, {"file": file, "blocks": 200, "store": 1, "places": PLACES, "store_bytes": 60, "head": 3, "faults": faults, "enough": enough, "late": 2})
    lines = serve.Sequences(model.forward, (COUNT, LENGTH, VOCABULARY), 256, lambda raised, words: told.append((raised, list(words))), *model.stores)
    wanted = []

    def read():
        while told:
            (raised, words), count = told.pop(0), wanted.pop(0)
            assert not raised, "a call fails"
            report = words[count:]
            seen[0] += count
            while report:
                kind, _, _, size, good, *report = report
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
                spot, text = dice.choice(list(lines.shelf.items()))
                source, keep, tokens = name, 0, [*(token for token in text if token >= 0), 7][:LENGTH]
                late += [2, at, *spot]
            entries += [name, source, keep, len(tokens), 0, 1, *tokens]
            if dice.random() < 0.2:
                late += [dice.choice([2, 3]), at, 1, dice.randrange(PLACES)]
        wanted.append(len(names))
        lines.step(0, array("I", [*entries, serve.FAILED, *[0] * len(names), *notes, *late]))
        dice.random() < 0.3 and lines.finish()
        read()
    lines.finish()
    read()
    return seen


file = abspath(sys.argv[1] if sys.argv[1:] else f"{here}/../vllm/model.py")
errors, all_told = io.StringIO(), [0, 0]
with contextlib.redirect_stderr(errors):
    for seed in range(30):
        all_told = [a + b for a, b in zip(all_told, play(seed, file, random.Random(seed).sample(range(2, STEPS), 9)))]
    assert "not called any more" not in errors.getvalue()
    whole = play(99, file, [])
    off = [play(seed, file, [5, 6, 7], 9)[1] for seed in range(20)]
assert whole[0] == whole[1], "a drafter that never fails leaves answers without guesses"
assert 0 < all_told[1] < all_told[0], all_told
assert errors.getvalue().count("not called any more") == 20 and max(off) < 30, "a drafter that always fails is called again and again"
print(f"ok   {all_told[1]} of {all_told[0]} answers have guesses, all from a drafter that knows the whole text, and one that always fails is switched off")
