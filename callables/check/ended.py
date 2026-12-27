import atexit
import ctypes
import json
import socket
import subprocess
import sys
import time
from array import array
from concurrent.futures import ThreadPoolExecutor
from os.path import abspath, dirname

pool = ThreadPoolExecutor(1)


def open(config, limits, budget):
    pool.submit(time.sleep, 60)
    atexit.register(print, "cleaned up", flush=True)
    ctypes.CDLL(None).printf(b"written in C\n")
    return lambda mode, moves, rows: [[1] * want for *_, want, _ in rows], 1


if __name__ == "__main__":
    ours, theirs = socket.socketpair()
    process = subprocess.Popen([sys.executable, f"{dirname(abspath(__file__))}/../process/serve.py", abspath(__file__)], stdin=theirs, stdout=subprocess.PIPE, text=True)
    config = json.dumps({}).encode()
    ours.sendall(array("I", [4, 64, 1000, len(config)]).tobytes() + config)
    ours.recv(4)
    begun = time.monotonic()
    for end in (ours, theirs):
        end.shutdown(socket.SHUT_RDWR)
    said, _ = process.communicate(timeout=100)
    assert process.returncode == 0 and "cleaned up" in said and "written in C" in said, (process.returncode, said)
    assert time.monotonic() - begun < 30, "a thread of the callable that is still busy keeps the process from ending"
    print("ok   a process cleans up and ends, also when a thread of its callable is still busy")
