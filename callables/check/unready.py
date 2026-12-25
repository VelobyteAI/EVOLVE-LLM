import ctypes
import json
import select
import sys
import tempfile
from os import _exit
from os.path import abspath, dirname

MENU = {"seed": {"form": "number", "state": "same"}}
WORDS, FAILED, AGAIN, LATER = 1000, 2**32 - 1, 2**32 - 2, 2**31


def open(config, limits, budget):
    passes, lands = [], [None] * 3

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


if __name__ == "__main__":
    for then in ("goes on", "raises", "dies"):
        got = play(sys.argv[1], then)
        assert got == [AGAIN] * 3, f"after a schema that is not ready, a child that {then} gives {got}"
    print("ok   what rests on an entry that is not ready is not ready, also after an error or a new child")
