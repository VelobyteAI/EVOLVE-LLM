import json
import sys
import tempfile
from array import array
from os.path import abspath, dirname

here = dirname(abspath(__file__))
sys.path.insert(0, f"{here}/../process")
import serve

VOCABULARY, LENGTH, ROWS, PROMPT = 1000, 64, 4, 20
menu = {0: b'{"type": "json_object"}', 1: b'{"from": %d}' % PROMPT}
SCHEMA = [word for place, value in menu.items() for word in (place, len(value), *value)]


def play(plant, late, ahead):
    model, told = serve.Model(f"{here}/shaped_later.py", 1), []
    with tempfile.NamedTemporaryFile() as count:
        model.open([ROWS, LENGTH, VOCABULARY], 2048, {"plant": plant, "late": late, "pause": 0.0005, "count": count.name})
    end, reply = model.module.END, model.module.REPLY
    lines = serve.Sequences(model.forward, (ROWS, LENGTH, end + 1), 2048, lambda raised, words: told.append(list(words)), *model.stores)
    prompt = list(range(100, 100 + PROMPT))
    texts, keeps, waits = [list(prompt) for _ in range(ROWS)], [0] * ROWS, 0

    def send(rows):
        batch = [word for name, keep, tokens in rows for word in (name, name, keep, len(tokens), 0, 1, *tokens)]
        settings = [word for name, *_ in rows for word in ((len(SCHEMA), *SCHEMA) if name % 2 else (0,))]
        lines.step(0, array("I", batch + [serve.FAILED] + settings))

    for _ in range(200):
        if len(texts[1]) >= PROMPT + len(reply):
            break
        calls = [[(name, keeps[name], text[keeps[name] :]) for name, text in enumerate(texts)]]
        calls += [[(name, len(text) + step, [serve.LATER + len(text) + step]) for name, text in enumerate(texts)] for step in range(ahead)]
        for call in calls:
            send(call)
        lines.finish()
        answers = [told.pop(0) for _ in calls]
        for name, text in enumerate(texts):
            mine = [answer[name] for answer in answers]
            assert serve.FAILED not in mine, "an entry fails"
            if serve.AGAIN in mine:
                assert name % 2 and set(mine) == {serve.AGAIN}, "an entry without a schema waits"
                waits, keeps[name] = waits + 1, 0
            else:
                text += mine
                keeps[name] = len(text) - 1
    assert bool(waits) == bool(late), f"{waits} entries had to wait"
    return all(text[PROMPT:][: len(reply)] == reply for text in texts[1::2]), texts[0]


plain = play("none", 0, 0)[1]
for late in (0, 3):
    for ahead in (0, 1, 2, 5):
        right, other = play("none", late, ahead)
        assert right, f"a reply leaves its schema with {ahead} calls ahead"
        assert other[: len(plain)] == plain[: len(other)], "a reply without a schema changes"
for plant, ahead in (("every call", 1), ("every call", 5), ("open calls", 2), ("open calls", 5)):
    assert not play(plant, 0, ahead)[0], f"the planted fault is not found: {plant}, {ahead} ahead"
print("ok   a choice under a schema waits for the answer before it, and two planted faults are found")
