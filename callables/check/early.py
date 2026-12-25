import random
import sys
from array import array
from os.path import dirname

sys.path.insert(0, f"{dirname(__file__)}/../process")
import serve

LENGTH, WORDS = 64, 1000
SCHEMA = [0, 1, 55]


def choose(text, settings):
    return hash((*text, *settings)) % WORDS


class Card:
    def __init__(self, late, waits):
        self.late, self.waits, self.texts, self.last, self.fed = late, waits, {}, {}, 0

    def hold(self, texts):
        before = dict(self.texts)
        for name, source, keep, _ in texts:
            self.texts[name] = before.get(source, [])[:keep]

    def forward(self, mode, moves, rows):
        results = []
        for name, past, new, want, settings in rows:
            assert self.texts[name][: len(past)] == past, "the history is not what the card holds"
            self.fed += len(new)
            last = self.last.get(name)
            if new == [-1] and last is False:
                results.append(False)
                continue
            text = self.texts[name] = past + ([last] if new == [-1] else new)
            if want and settings and self.waits:
                self.waits -= 1
                results.append(False)
            else:
                results.append([choose(text[: end + 1], settings) for end in range(len(text) - want, len(text))])
            self.last[name] = results[-1][-1] if results[-1] else results[-1]
        pauses = [None] * self.late
        return (lambda: pauses.pop() if pauses else results) if self.late else results


def play(late, waits, budget, seed):
    dice, card, told = random.Random(seed), Card(late, waits), []
    memory = (4 * LENGTH, 1, None, card.hold)
    lines = serve.Sequences(card.forward, (4, LENGTH, WORDS), budget, lambda raised, words: told.append((raised, list(words))), memory=memory)

    def send(*entries):
        batch = [word for name, keep, tokens, want, _ in entries for word in (name, name, keep, len(tokens), 0, want, *tokens)]
        lines.step(0, array("I", batch + [serve.FAILED] + [word for *_, settings in entries for word in (len(settings), *settings)]))

    def read():
        lines.finish()
        raised, words = told.pop(0)
        assert not raised
        return words

    prompt, other = [[dice.randrange(WORDS) for _ in range(40)] for _ in range(2)]
    text, asked, fed = list(prompt), 0, 0
    while True:
        asked += 1
        send((1, 0, text, 1, SCHEMA), (2, 0, other, 1, []))
        send((1, len(text), [serve.LATER + len(text)], 1, SCHEMA))
        first, beside = read()
        second, = read()
        assert beside == choose(other, []), "an entry without a schema has to wait"
        if first != serve.AGAIN:
            break
        assert second == serve.AGAIN, "an answer is told that rests on one not ready"
        fed = fed or card.fed
    assert first == choose(text, SCHEMA) and second == choose([*text, first], SCHEMA), "a wrong answer"
    assert asked == waits + 1, f"asked {asked} times"
    assert not waits or card.fed <= fed + waits * (len(other) + 4), f"the prompt is computed again: {card.fed} tokens fed"


for seed in range(5):
    for late in (0, 3):
        for waits in (0, 1, 4):
            for budget in (9, 200):
                play(late, waits, budget, seed)
print("ok   an entry that is not ready yet holds up no other and keeps its text")
