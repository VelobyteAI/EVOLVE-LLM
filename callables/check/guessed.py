import contextlib
import io
import sys
from array import array
from os.path import abspath, dirname

sys.path.insert(0, f"{dirname(abspath(__file__))}/../process")
import serve

told, budget = [], 8


def forward(mode, moves, rows):
    guesses = {row: (len(past) + len(new) + 1, [name] * most) for row, (name, past, new, *_) in enumerate(rows) if name != 3}

    def read():
        read.guesses = guesses
        return [None if name == 4 else False if name == 5 else [7] * want for name, _, _, want, _ in rows]

    return read


def plain(mode, moves, rows):
    return [[7] * want for _, _, _, want, _ in rows]


def send(lines, *entries, given=()):
    told.clear()
    words = [word for name in given for word in (name, name, 0, 0, 0, 0)]
    words += [word for name, tokens, draw, want in entries for word in (name, name, 0, len(tokens), draw, want, *tokens)]
    lines.step(0, array("I", words))
    lines.finish()
    return told[0]


def expect(name, found, wanted):
    if found != wanted:
        sys.exit(f"FAIL {name}: {found} and not {wanted}")
    print(f"ok   {name}")


def fresh(call=forward, room=budget, count=9):
    return serve.Sequences(call, (count, 64, 100), room, lambda raised, words: told.append(list(words)))


most = 2
expect("each guess has its entry, its place and its tokens", send(fresh(), (1, [11, 12], 0, 1), (2, [13], 0, 1)), [7, 7, 5, 0, 3, 2, 1, 1, 5, 1, 2, 2, 2, 2])
expect("an entry without a guess has no line", send(fresh(), (3, [11], 0, 1), (2, [13], 0, 1)), [7, 7, 5, 1, 2, 2, 2, 2])
with contextlib.redirect_stderr(io.StringIO()):
    expect("an entry that fails, waits or wants nothing has no line", send(fresh(), (4, [11], 0, 1), (5, [12], 0, 1), (6, [13], 0, 0), (2, [14], 0, 1)), [serve.FAILED, serve.AGAIN, 7, 5, 3, 2, 2, 2, 2])
expect("an entry in several passes tells its last guess", send(fresh(), (1, [9] * 20, 0, 1)), [7, 5, 0, 21, 2, 1, 1])
expect("an entry that draws tells its last guess", send(fresh(), (1, [9], 2, 3)), [7, 7, 7, 5, 0, 4, 2, 1, 1])
expect("texts given back count along", send(fresh(), (1, [11], 0, 1), given=(7, 8)), [7, 5, 2, 2, 2, 1, 1])
expect("a file without guesses reports none", send(fresh(plain), (1, [11], 0, 1)), [7])
most = 100
words = send(fresh(room=64, count=60), *((name, [11], 0, 1) for name in range(6, 60)))
expect("a report never grows too long", (len(words) - 54, words[54::104]), (39 * 104, [5] * 39))
