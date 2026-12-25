import json
import random
import sys
import time
from array import array
from os.path import abspath, dirname

sys.path[:0] = [dirname(abspath(__file__)), f"{dirname(abspath(__file__))}/../process"]
import serve

ROWS, LENGTH, VOCABULARY, ROOM = 8, 256, 151936, 4
WARM = [0, 3, *b"0.8", 1, 3, *b"0.9", 4, 2, *b"42"]
limits, budget, dice = [ROWS, LENGTH, VOCABULARY], 2048, random.Random(5)
model = serve.Model(f"{dirname(abspath(__file__))}/model.py", 1)
model.open(limits, budget, {**json.load(open(sys.argv[1])), "early_room": ROOM})
told = []
lines = serve.Sequences(model.forward, limits, budget, lambda raised, words: told.append((raised, list(words))), *model.stores)


def call(entries):
    batch = [word for name, keep, tokens, want, _ in entries for word in (name, name, keep, len(tokens), 0, want, *tokens)]
    lines.step(0, array("I", batch + [serve.FAILED] + [word for *_, settings in entries for word in (len(settings), *settings)]))


def answers(entries):
    while not told:
        lines.look()
    raised, words = told.pop(0)
    assert not raised and serve.FAILED not in words, "a call fails"
    for _, _, _, want, _ in entries:
        yield words[:want]
        words = words[want:]


def ask(entries):
    call(entries)
    return list(answers(entries))


class Text:
    def __init__(self, n):
        self.settings = WARM if n % 3 == 2 else []
        self.prompt = [dice.randrange(1000, 90000) for _ in range(dice.randrange(5, 40))]
        self.whole = list(self.prompt)
        (chosen,), = ask([(0, 0, self.prompt, 1, self.settings)])
        while len(self.whole) < LENGTH - 1:
            self.whole.append(chosen)
            (chosen,), = ask([(0, len(self.whole) - 1, [chosen], 1, self.settings)])


texts = [Text(n) for n in range(12)]
print("the replies to compare with are there", flush=True)
rows, checked, kinds = {}, 0, dict.fromkeys(("usual", "a new text", "a reply less", "too many guesses", "a pause", "ahead"), 0)
for turn in range(700):
    kind = dice.choices(list(kinds), (80, 4, 4, 2, 0.4, 4))[0]
    if len(rows) < 3:
        kind = "a new text"
    kinds[kind] += 1
    if kind == "a reply less":
        del rows[dice.choice(list(rows))]
    if kind == "a pause":
        time.sleep(1.5)
    entries, own = [], []
    if kind == "a new text" and len(rows) < ROWS:
        name, text = dice.choice([n for n in range(ROWS) if n not in rows]), dice.choice(texts)
        entries.append((name, 0, text.prompt, 1, text.settings))
        own.append((name, text, len(text.prompt), 0))
    for name, (text, end) in rows.items():
        count = 0 if kind == "ahead" else min(dice.choice((0, 0, 1, 2, 4, 4)) + 3 * (kind == "too many guesses"), LENGTH - end - 2)
        right = dice.randrange(count + 1)
        guesses = text.whole[end + 1 : end + 1 + right]
        if right < count:
            guesses += [(text.whole[end + 1 + right] + 1) % 90000, *(dice.randrange(1000, 90000) for _ in range(count - right - 1))]
        entries.append((name, end, [text.whole[end], *guesses], count + 1, text.settings))
        own.append((name, text, end + 1, right))
    call(entries)
    if kind == "ahead":
        more = [(name, start, [serve.LATER + start], 1, text.settings) for name, text, start, _ in own if start < LENGTH - 8]
        call(more)
    for (name, text, start, right), got in zip(own, answers(entries)):
        assert got[: right + 1] == text.whole[start : start + right + 1], f"turn {turn}, {kind}, sequence {name}: {got[: right + 1]} and not {text.whole[start : start + right + 1]}"
        checked += right + 1
        rows[name] = text, start + right
    if kind == "ahead":
        for (name, start, *_), (got,) in zip(more, answers(more)):
            text = rows[name][0]
            assert got == text.whole[start + 1], f"turn {turn}, ahead, sequence {name}"
            rows[name] = text, start + 1
    rows = {name: (text, end) for name, (text, end) in rows.items() if end < LENGTH - 8}
print(f"ok   {checked} answers are the same, with", ", ".join(f"{count} times {kind}" for kind, count in kinds.items()))
