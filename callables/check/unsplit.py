import contextlib
import io
import sys
from array import array
from os.path import abspath, dirname

sys.path.insert(0, sys.argv[1] if sys.argv[1:] else f"{dirname(abspath(__file__))}/../process")
import serve
from blocks import Blocks

SIZE, TEXT = 4, [11, 12]
card, host, cells, kept, late, passes = Blocks(range(9), SIZE), Blocks(range(9), SIZE), {}, {}, [], []


def spots(pool, name, end):
    return [(block, n) for block in pool.held.get(name, []) for n in range(SIZE)][:end]


def hold(texts):
    late.extend(card.arrange(texts))


def carry(source, target, length):
    host.take(target, length)
    kept.update(zip(spots(host, target, length), map(cells.get, spots(card, source[1], length))))


def forward(mode, moves, rows):
    copies = late[:]
    late.clear()
    passes.append(rows)
    if len(passes) == 2:
        raise RuntimeError("planted: the pass that has to fill the new block fails")
    for old, new in copies:
        cells.update({(new, n): cells.get((old, n)) for n in range(SIZE)})
    for name, past, new, *_ in rows:
        cells.update(zip(spots(card, name, len(past) + len(new))[len(past) :], new))
    return [False] * len(rows)


lines = serve.Sequences(forward, (4, 16, 100), 64, lambda *_: None, ((1, 1, 0),), carry, (36, SIZE, 4, hold))
again = [0, 0, len(TEXT), 1, 0, 1, serve.LATER + len(TEXT)]
other = [1, 0, len(TEXT), 1, 0, 1, 13]
save = [1, 0, 0, 1, 0]
with contextlib.redirect_stderr(io.StringIO()):
    for entries, count, notes in (([0, 0, 0, len(TEXT), 0, 1, *TEXT], 1, []), (again + other, 2, []), (again, 1, save)):
        lines.step(0, array("I", [*entries, serve.FAILED, *[0] * count, *notes]))
assert len(passes) == 2, "the pass that fails did not run"
stored = lines.shelf[1, 0].tokens
found = [kept.get(spot) for spot in spots(host, (1, 0), len(TEXT))]
if stored != TEXT or found != TEXT:
    sys.exit(f"FAIL the store has {found} under the text {stored}")
print("ok   a text that only waits keeps its block when the pass beside it fails, and is stored right")
