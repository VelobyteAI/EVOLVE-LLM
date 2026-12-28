import sys
from array import array
from os.path import abspath, dirname

here = dirname(abspath(__file__))
sys.path[:0] = [f"{sys.argv[1]}" if len(sys.argv) > 1 else f"{here}/../process"]
import serve

LATER, FAILED = serve.LATER, serve.FAILED
state, shelf, last, flying, told = {}, {}, {}, [], []


def forward(mode, moves, rows):
    state.update([(target, state[source][:keep]) for source, target, keep in moves])
    work = [4, [(name, list(past), new, want) for name, past, new, want, _ in rows]]
    flying.append(work)

    def read():
        for other in flying:
            other[0] -= other[0] > 0
        if work[0]:
            return None
        flying.remove(work)
        answers = []
        for name, past, new, want in work[1]:
            state[name] = state.get(name, [])[: len(past)] + ([last[name]] if new == [-1] else new)
            answers.append([(sum(state[name][: end + 1]) + end) % 90 for end in range(len(state[name]) - want, len(state[name]))])
            last[name] = answers[-1][-1] if want else None
        return answers

    read.ready = lambda: not work[0] and work[1][0][0] not in {row[0] for other in flying[: flying.index(work)] for row in other[1]}
    return read


def carry(source, target, length):
    text = (shelf if source[0] else state)[source if source[0] else source[1]]
    if len(text) < length:
        return False
    if target[0]:
        shelf[target] = text[:length]
    else:
        state[target[1]] = text[:length]


def ask(*entries, notes=()):
    words = [word for sequence, keep, tokens in entries for word in (sequence, sequence, keep, len(tokens), 0, 1, *tokens)]
    lines.step(0, array("I", [*words, FAILED, *[0] * len(entries), *notes]))


def fails(why):
    print(f"FAIL {why}")
    sys.exit(1)


lines = serve.Sequences(forward, (4, 64, 100), 64, lambda raised, words: told.append((raised, list(words))), ((1, 4, 0),), carry)
ask((0, 0, [5, 6, 7]), (2, 0, [9]))
ask((0, 3, [LATER + 3]))
if len(told) > 1:
    fails("no call is out when the note comes, so this says nothing")
ask((1, 0, [8]), notes=[1, 0, 0, 1, 2])
lines.finish()
text = [5, 6, 7, told[0][1][0]]
if shelf.get((1, 2)) != text or serve.Text.known(lines.shelf[1, 2]) != text:
    fails(f"a save copied {shelf.get((1, 2))} while the last answers were out, and the text is {text}")
if len(told) != 3 or any(raised for raised, _ in told):
    fails("the calls around a save are not told once each")
ask((3, 0, [*text, 4]), notes=[2, 0, 1, 2])
lines.finish()
whole = [*text, 4]
if state[3] != whole or told[3][1] != [(sum(whole) + 4) % 90]:
    fails("a text that goes on from the copy gets another answer")
print("ok   a save waits for the answers that are still out, and copies the whole text")
