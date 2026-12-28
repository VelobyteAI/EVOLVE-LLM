import ctypes
import json
import select
import sys
import tempfile
import time
from os import _exit
from os.path import abspath, dirname
from pathlib import Path

U = ctypes.c_uint32


def open(config, limits, budget):
    ends = Path(config["ends"])
    if ends.exists() and time.time() < float(ends.read_text()):
        _exit(1)

    def forward(mode, moves, rows):
        if ends.exists():
            if not float(ends.read_text()):
                ends.unlink()
            _exit(1)
        return [[len(row[1]) + len(row[2])] * row[3] for row in rows]

    return forward, 1


def words(values):
    return (U * len(values))(*values)


def play(library, seconds, leaves=0.0):
    with tempfile.TemporaryDirectory() as folder:
        copy, ends = Path(folder, "process.so"), Path(folder, "ends")
        copy.write_bytes(Path(library).read_bytes())
        port = ctypes.CDLL(str(copy))
        config = json.dumps({"command": [sys.executable, f"{dirname(abspath(__file__))}/../process/serve.py", abspath(__file__)], "ends": str(ends)}).encode()
        assert not port.callable_open(config, ctypes.c_size_t(len(config)), words([4, 64, 1000]), ctypes.c_size_t(3), words([0, 0]), ctypes.c_size_t(2))
        watch, state = port.callable_begin(words([0])), 0
        begun = time.time()
        until = seconds and begun + seconds
        ends.write_text(str(until))
        batch = words([1, 1, 0, 3, 0, 1, 7, 8, 9])
        assert not port.callable_submit(1, 0, batch, ctypes.c_size_t(len(batch)), ctypes.c_size_t(1))
        while not state and not (leaves and time.time() - begun > leaves):
            select.select([watch], [], [], 0.2 if leaves else 200)
            if ends.exists() and until and time.time() > until:
                ends.unlink()
            state = port.callable_collect(ctypes.byref(U()), ctypes.byref(U()), (U * 5000)(), ctypes.c_size_t(5000))
        took, begun = time.time() - begun, time.time()
        port.callable_close()
        return state, took, time.time() - begun


def main(library, pauses):
    pauses = [int(pause) for pause in pauses.split(",")]
    state, took, _ = play(library, 0)
    assert state == 1 and took < pauses[1], f"a child that ends once is answered with {state} after {took:.1f} seconds"
    print(f"ok   a child that ends once is started again at once: {took:.1f} s")
    state, took, _ = play(library, sum(pauses[:3]) + pauses[3] / 2)
    assert state == 1 and sum(pauses[:4]) <= took < sum(pauses), f"a child that is back after a while is answered with {state} after {took:.1f} seconds"
    print(f"ok   a child that is back in the middle of the fourth pause stays: {took:.1f} s")
    state, took, _ = play(library, 10 * sum(pauses) + 100)
    assert state == -1, f"a child that never comes back is answered with {state}"
    assert took >= sum(pauses), f"a child is given up after {took:.1f} seconds, before the pauses are over"
    print(f"ok   a child that never comes back is given up when the pauses are over: {took:.1f} s")
    state, took, closing = play(library, 1000, sum(pauses[:2]) + pauses[2] / 2)
    assert not state and closing < 0.5, f"closing in a pause gives {state} and takes {closing:.1f} seconds"
    print(f"ok   closing in a pause does not wait for its end: {closing:.2f} s")


if __name__ == "__main__":
    main(*sys.argv[1:])
