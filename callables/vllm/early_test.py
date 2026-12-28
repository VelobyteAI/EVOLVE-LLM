import gc
import json
import random
import sys
import time
from array import array
from os.path import abspath, dirname

sys.path[:0] = [dirname(abspath(__file__)), f"{dirname(abspath(__file__))}/../process"]
import serve

NEEDS, SECONDS = ("vllm", "card"), 180
ROWS, LENGTH, VOCABULARY, ROOM = 8, 256, 151936, 4
WARM = [0, 3, *b"0.8", 1, 3, *b"0.9", 4, 2, *b"42"]
limits, budget, dice = [ROWS, LENGTH, VOCABULARY], 2048, random.Random(5)
model = serve.Model(sys.argv[2] if sys.argv[2:] else f"{dirname(abspath(__file__))}/model.py", 1)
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
REAL = {name: getattr(model.module, name) for name in ("launch", "release")}
rows, checked, kinds = {}, 0, dict.fromkeys(("usual", "a new text", "a reply less", "too many guesses", "a pause", "ahead", "ahead beside guesses", "a failed launch", "a failed release", "a failed early launch", "a dead clock"), 0)
lost, unread = False, 0


def failing(name, early):
    real = getattr(model.module, name)

    def fails(worker, *rest):
        if name == "launch" and (rest[-1] is True) == early:
            return real(worker, *rest)
        setattr(model.module, name, real)
        raise MemoryError(f"planted: {name} fails")

    setattr(model.module, name, fails)


for turn in range(1000):
    kind = "a dead clock" if turn == 950 else dice.choices(list(kinds), (80, 4, 4, 2, 0.4, 4, 12, 1, 1, 0, 0))[0]
    kind = "a failed early launch" if turn == 300 else kind
    late = turn >= 600 and not unread and len(rows) > 2
    kind = "ahead beside guesses" if late else kind
    if len(rows) < 3:
        kind = "a new text"
    kinds[kind] += 1
    if kind == "a reply less":
        del rows[dice.choice(list(rows))]
    if kind == "a pause":
        time.sleep(1.5)
    if kind == "a dead clock":
        from gate import Gate

        for gate in gc.get_objects():
            if isinstance(gate, Gate):
                gate.watch.kill()
        time.sleep(1)
    entries, own = [], []
    if kind == "a new text" and len(rows) < ROWS:
        name, text = dice.choice([n for n in range(ROWS) if n not in rows]), dice.choice(texts)
        entries.append((name, 0, text.prompt, 1, text.settings))
        own.append((name, text, len(text.prompt), 0))
    for name, (text, end) in rows.items():
        count = int(not entries) if late else 0 if kind == "ahead" else min(dice.choice((0, 0, 1, 2, 4, 4)) + 3 * (kind == "too many guesses"), LENGTH - end - 2)
        right = dice.randrange(count + 1)
        guesses = text.whole[end + 1 : end + 1 + right]
        if right < count:
            guesses += [(text.whole[end + 1 + right] + 1) % 90000, *(dice.randrange(1000, 90000) for _ in range(count - right - 1))]
        whole = text.whole[: end + 1] if lost else [text.whole[end]]
        entries.append((name, 0 if lost else end, [*whole, *guesses], count + 1, text.settings))
        own.append((name, text, end + 1, right))
    lost = False
    if kind.startswith("a failed"):
        failing(*{"a failed launch": ("launch", True), "a failed early launch": ("launch", False), "a failed release": ("release", None)}[kind])
        call(entries)
        lines.finish()
        lost, planted = told[-1][0], getattr(model.module, ("release" if kind.endswith("release") else "launch")).__name__ == "fails"
        if planted:
            setattr(model.module, *([(("release" if kind.endswith("release") else "launch"), REAL[("release" if kind.endswith("release") else "launch")])][0]))
        if lost:
            told.pop()
            continue
    else:
        late and failing("launch", False)
        call(entries)
    more = []
    late = late and model.module.launch is REAL["launch"]
    model.module.launch = REAL["launch"]
    if kind.startswith("ahead"):
        counts = {name: want for name, _, _, want, _ in entries}
        more = [(name, start, [serve.LATER + start], 1, text.settings) for name, text, start, _ in own if start < LENGTH - 8 and counts[name] == 1]
        if more:
            call(more)
    for (name, text, start, right), got in zip(own, answers(entries)):
        assert got[: right + 1] == text.whole[start : start + right + 1], f"turn {turn}, {kind}, sequence {name}: {got[: right + 1]} and not {text.whole[start : start + right + 1]}"
        checked += right + 1
        rows[name] = text, start + right
    if more and late:
        lines.finish()
        lost, _ = told.pop(0)
        assert lost, "a call that goes on from a text that is gone should fail"
        unread += 1
    elif more:
        for (name, start, *_), (got,) in zip(more, answers(more)):
            text = rows[name][0]
            assert got == text.whole[start + 1], f"turn {turn}, ahead, sequence {name}"
            rows[name] = text, start + 1
    rows = {name: (text, end) for name, (text, end) in rows.items() if end < LENGTH - 8}
print(f"ok   {checked} answers are the same, with", ", ".join(f"{count} times {kind}" for kind, count in kinds.items()))
assert unread, "no call went ahead of a failed early launch"
print(f"ok   {unread} calls that went ahead of a failed early launch failed too, and were asked again")
