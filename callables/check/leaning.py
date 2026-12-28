import contextlib
import io
import sys
from array import array
from os.path import abspath, dirname

sys.path.insert(0, sys.argv[1] if sys.argv[1:] else f"{dirname(abspath(__file__))}/../process")
import serve

LIMITS = (4, 16, 1000)


class Line:
    def __init__(self, falls=None):
        self.events, self.held, self.state, self.falls, self.answers = [], set(), {}, falls, {}
        self.lines = serve.Sequences(self.forward, LIMITS, 64, self.tell, memory=(64, 1, None, self.hold))
        finish = self.lines.finish
        self.lines.finish = lambda calls=None: (self.held.clear(), finish(calls)) if calls != [] else None

    def hold(self, texts):
        before = dict(self.state)
        for sequence, source, keep, _ in texts:
            self.state[sequence] = before.get(source, [])[:keep]

    def forward(self, mode, moves, rows):
        name, results = rows[0][2][-1], []
        self.events.append(f"begin {name}")
        for sequence, history, tokens, *_ in rows:
            assert self.state.get(sequence, [])[: len(history)] == history, f"{sequence} goes on from {history}, which isn't there"
            self.state[sequence] = [*history, *tokens]
            results.append([answer(self.state[sequence])])

        def read():
            if name in self.held:
                return None
            if self.falls == "call" and name == 14:
                raise RuntimeError("planted: the older call fails")
            return [None, *results[1:]] if self.falls == "entry" and name in (14, 24) else results

        read.ready = lambda: name not in self.held
        return read

    def tell(self, raised, words):
        self.events.append("fall" if raised else f"tell {words}")

    def step(self, *entries):
        words = [word for sequence, source, keep, *tokens in entries for word in (sequence, source, keep, len(tokens), 0, 1 if tokens else 0, *tokens)]
        self.lines.step(0, array("I", [*words, serve.FAILED, *[0] * len(entries)]))

    def settle(self):
        while self.lines.unread and self.lines.look():
            pass


def answer(text):
    return sum((place + 1) * token for place, token in enumerate(text)) % LIMITS[2]


def told(*texts):
    return f"tell {[serve.FAILED if text is None else answer(text) for text in texts]}"


def expect(what, found, wanted):
    if found != wanted:
        sys.exit(f"FAIL {what}: {found} and not {wanted}")


def begun(falls=None):
    line = Line(falls)
    line.step((0, 0, 0, 11, 12, 13))
    line.settle()
    line.held.add(14)
    line.step((0, 0, 3, 14))
    line.events.clear()
    return line


line = begun()
line.step((1, 0, 2, 15))
line.settle()
expect("a text that begins like one in flight waits for it", line.events, ["begin 15", told([11, 12, 15])])
line.step((2, 0, 4, 16))
line.settle()
expect("a text that begins with what is in flight doesn't wait for it", line.events[2:], [told([11, 12, 13, 14]), "begin 16", told([11, 12, 13, 14, 16])])

for falls in ("call", "entry"):
    with contextlib.redirect_stderr(io.StringIO()):
        line, fallen = begun(falls), "fall" if falls == "call" else told(None)
        line.held.add(15)
        line.step((1, 0, 2, 15))
        line.held.discard(14)
        line.settle()
        line.held.clear()
        line.settle()
        expect(f"the older {falls} fails, and a text beside it", line.events, ["begin 15", fallen, told([11, 12, 15])])
        line.step((1, 1, 3, 17))
        line.step((2, 0, 2, 18))
        line.settle()
        expect(f"after the older {falls} failed, what goes on", line.events[3:], ["begin 17", told([11, 12, 15, 17]), told(None)])

        line = begun(falls)
        line.step((1, 0, 4, 16))
        line.settle()
        expect(f"the older {falls} fails, and a text that rests on it", line.events, [fallen, told(None)])

for what, entries, after in (
    ("cut back", [(0, 0, 1, 19)], [told([11, 19])]),
    ("replaced", [(0, 0, 0, 19)], [told([19])]),
    ("given back", [(0, 0, 0), (2, 2, 0, 19)], [told([19])]),
):
    line = begun()
    line.held.add(15)
    line.step((1, 0, 2, 15))
    line.held.discard(14)
    line.settle()
    line.events.clear()
    line.step(*entries)
    line.settle()
    line.held.clear()
    line.settle()
    expect(f"the text it began like is {what}, and the new one", sorted(line.events), sorted(["begin 19", told([11, 12, 15]), *after]))
    line.step((1, 1, 3, 17))
    line.settle()
    expect(f"the text it began like is {what}, and the new one later", line.events[-1], told([11, 12, 15, 17]))
print("ok   a text waits for the one it goes on from only if it takes what is still in flight, and stands when that one falls, shrinks or goes")
