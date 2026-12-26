import contextlib
import ctypes
import io
import json
import select
import sys
import tempfile
from array import array
from os import _exit
from os.path import abspath, dirname
from pathlib import Path

MENU = {"seed": {"form": "number", "state": "same"}}
WORDS, FAILED, AGAIN, LATER = 1000, 2**32 - 1, 2**32 - 2, 2**31


def open(config, limits, budget):
    passes, lands = [], [None] * 3

    def beside(mode, moves, rows):
        passes.append([(sequence, len(history), len(tokens)) for sequence, history, tokens, *_ in rows])
        with Path(config["log"]).open("a") as log:
            log.write(json.dumps(passes[-1]) + "\n")
        if any(sequence == 2 for sequence, *_ in rows) and not any(sequence == 2 for entries in passes[:-1] for sequence, *_ in entries):
            raise RuntimeError("planted")
        first = len([entries for entries in passes if any(sequence == 1 for sequence, *_ in entries)]) == 1
        answers = [False if row[0] == 1 and first else [len(row[1]) + len(row[2])] * row[3] for row in rows]
        return lambda: answers

    if config.get("log"):
        return beside, 1

    def forward(mode, moves, rows):
        passes.append(rows)
        if len(passes) == 2 and config["then"] == "raises":
            raise RuntimeError("planted")
        if len(passes) == 2 and config["then"] == "dies":
            _exit(1)
        answers = [False if row[4] else [len(row[1]) + len(row[2])] * row[3] for row in rows]
        waits = list(lands)
        return lambda: waits.pop() if waits else answers

    return forward, 1


def play(library, then):
    U = ctypes.c_uint32
    words = lambda values: (U * len(values))(*values)
    with tempfile.NamedTemporaryFile() as copy:
        copy.write(__builtins__.open(library, "rb").read())
        copy.flush()
        port = ctypes.CDLL(copy.name)
        config = json.dumps({"command": [sys.executable, f"{dirname(abspath(__file__))}/../process/serve.py", abspath(__file__)], "then": then}).encode()
        assert not port.callable_open(config, ctypes.c_size_t(len(config)), words([4, 64, WORDS]), ctypes.c_size_t(3), words([0, 0]), ctypes.c_size_t(2))
        watch, text, seed = port.callable_begin(words([0])), list(range(100, 110)), [0, 1, 55]
        for ticket, (keep, tokens) in enumerate([(0, text), (10, [LATER + 10]), (11, [LATER + 11])]):
            batch = words([1, 1, keep, len(tokens), 0, 1, *tokens, FAILED, len(seed), *seed])
            assert not port.callable_submit(ticket, 0, batch, ctypes.c_size_t(len(batch)), ctypes.c_size_t(1))
        got = {}
        while len(got) < 3:
            select.select([watch], [], [], 30)
            ticket, count, answer = U(), U(), (U * 5000)()
            while state := port.callable_collect(ctypes.byref(ticket), ctypes.byref(count), answer, ctypes.c_size_t(5000)):
                assert state == 1, "the callable is given up"
                got[ticket.value] = answer[0]
        port.callable_close()
        return [got[n] for n in range(3)]


def chain():
    sys.path.insert(0, f"{dirname(abspath(__file__))}/../process")
    import serve

    told = []

    def forward(mode, moves, rows):
        answers, waits = [[7] * want for *_, want, _ in rows], [None] * 2
        return lambda: waits.pop() if waits else answers

    lines = serve.Sequences(forward, (4, 64, WORDS), 64, lambda raised, words: told.extend(words))
    for sequence, source, keep, tokens in (1, 1, 10, [AGAIN]), (1, 1, 11, [LATER + 11]), (1, 1, 12, [LATER + 12]), (2, 1, 13, [LATER + 13]), (2, 2, 14, [LATER + 14]), (3, 3, 5, [LATER + 5]), (1, 1, 0, [1, 2, 3]), (1, 1, 3, [LATER + 3]):
        lines.step(0, array("I", [sequence, source, keep, len(tokens), 0, 1, *tokens]))
    lines.finish()
    return told


def anew():
    sys.path.insert(0, f"{dirname(abspath(__file__))}/../process")
    import serve

    told, calls = [], []

    def forward(mode, moves, rows):
        calls.append(rows)
        number = len(calls)

        def read():
            if number == 2:
                raise RuntimeError("planted")
            return [False] if number == 1 else [[7] * want for *_, want, _ in rows]

        return read

    lines = serve.Sequences(forward, (4, 64, WORDS), 64, lambda raised, words: told.append((raised, list(words))))
    for keep, tokens in (0, [1, 2, 3]), (3, [LATER + 3]):
        lines.step(0, array("I", [1, 1, keep, len(tokens), 0, 1, *tokens]))
    with contextlib.redirect_stderr(io.StringIO()):
        lines.finish()
    lines.step(0, array("I", [1, 1, 0, 3, 0, 1, 1, 2, 3]))
    lines.finish()
    return told


def beside(library, other, together):
    U = ctypes.c_uint32
    words = lambda values: (U * len(values))(*values)
    with tempfile.NamedTemporaryFile() as copy, tempfile.NamedTemporaryFile("r") as log:
        copy.write(__builtins__.open(library, "rb").read())
        copy.flush()
        port = ctypes.CDLL(copy.name)
        config = json.dumps({"command": [sys.executable, f"{dirname(abspath(__file__))}/../process/serve.py", abspath(__file__)], "log": log.name}).encode()
        assert not port.callable_open(config, ctypes.c_size_t(len(config)), words([4, 64, WORDS]), ctypes.c_size_t(3), words([0, 0]), ctypes.c_size_t(2))
        watch, text, seed, got = port.callable_begin(words([0])), list(range(100, 110)), [0, 1, 55], {}

        def collect(count):
            while len(got) < count:
                select.select([watch], [], [], 30)
                ticket, size, answer = U(), U(), (U * 5000)()
                while state := port.callable_collect(ctypes.byref(ticket), ctypes.byref(size), answer, ctypes.c_size_t(5000)):
                    assert state == 1, "the callable is given up"
                    got[ticket.value] = answer[0]

        for ticket, sequence in enumerate((1, other, 1)):
            batch = words([sequence, sequence, 0, len(text), 0, 1, *text, FAILED, len(seed), *seed])
            assert not port.callable_submit(ticket, 0, batch, ctypes.c_size_t(len(batch)), ctypes.c_size_t(1))
            together or collect(ticket + 1)
        collect(3)
        port.callable_close()
        passes = [json.loads(line) for line in log.read().splitlines()]
        return [got[n] for n in range(3)], [fed for entries in passes for sequence, _, fed in entries if sequence == 1]


if __name__ == "__main__":
    got = chain()
    assert got == [AGAIN] * 5 + [FAILED, 7, 7], f"calls in a new child that rest on one another, one that rests on nothing, and a text sent anew give {got}"
    got = anew()
    assert got == [(False, [AGAIN]), (True, []), (False, [7])], f"a text that was not ready, and whose next call then failed, sent anew: {got}"
    for then in ("goes on", "raises", "dies"):
        got = play(sys.argv[1], then)
        assert got == [AGAIN] * 3, f"after a schema that is not ready, a child that {then} gives {got}"
    for together in (False, True):
        got, fed = beside(sys.argv[1], 3, together)
        assert got == [AGAIN, 10, 10] and fed == [10, 1], f"a text that waits beside a call that goes well gives {got} and is fed {fed}"
        got, fed = beside(sys.argv[1], 2, together)
        assert got == [AGAIN, 10, 10] and fed[-1] == 10, f"after an error in another call, a text that waited gives {got} and is fed {fed}, and not computed anew"
    print("ok   what rests on an entry that is not ready is not ready, also after an error or a new child")
