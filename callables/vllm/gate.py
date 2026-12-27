import ctypes
import mmap
import os
import subprocess
import sys
import tempfile
import time
from itertools import cycle

import torch
from cuda.bindings import driver
from vllm.v1.worker.gpu import model_runner
from vllm.v1.worker.gpu.buffer_utils import UvaBuffer

LIMIT = 1.0
CALLS = 4
OPEN, ARMED, FREED, SINCE, BEAT = 0, 1, 2, 2, 3
WATCH = f"""
import mmap, os, sys, time
room, parent = mmap.mmap(int(sys.argv[1]), 4096), int(sys.argv[2])
words, times = memoryview(room).cast("I"), memoryview(room).cast("Q")
while os.getppid() == parent:
    times[{BEAT}] = time.monotonic_ns()
    time.sleep({LIMIT / 20})
    armed, since = words[{ARMED}], times[{SINCE}]
    if armed != words[{OPEN}] and time.monotonic_ns() - since > 1e9 * {LIMIT} and armed == words[{ARMED}]:
        words[{FREED}] += 1
        words[{OPEN}] = armed
words[{OPEN}] = words[{ARMED}]
"""


def widen():
    real = model_runner.set_default_max_concurrency
    model_runner.set_default_max_concurrency = lambda calls: real(max(CALLS, calls))


def agreed(result):
    code, *rest = result if isinstance(result, tuple) else (result,)
    if int(code):
        raise RuntimeError(f"the driver refuses a wait: {code!r}")
    return rest[0] if rest else None


class Gate:
    def __init__(self, rows):
        file, name = tempfile.mkstemp(dir="/dev/shm")
        os.unlink(name)
        os.ftruncate(file, 4096)
        self.room = mmap.mmap(file, 4096)
        self.words, self.times = memoryview(self.room).cast("I"), memoryview(self.room).cast("Q")
        place = ctypes.addressof(ctypes.c_char.from_buffer(self.room))
        agreed(driver.cuMemHostRegister(place, 4096, driver.CU_MEMHOSTREGISTER_DEVICEMAP))
        self.address, self.count = agreed(driver.cuMemHostGetDevicePointer(place, 0)), 0
        command = [sys.executable, "-I", "-c", WATCH, str(file), str(os.getpid())]
        self.watch = subprocess.Popen(command, pass_fds=[file], start_new_session=True)
        os.close(file)
        self.picks = cycle([UvaBuffer(rows, torch.int64) for _ in range(CALLS)])
        begun = time.monotonic()
        while not self.watched():
            if time.monotonic() - begun > 30:
                raise RuntimeError("the clock that lets the card go does not start")
            time.sleep(0.01)

    def watched(self):
        return time.monotonic_ns() - self.times[BEAT] < 5e8 * LIMIT

    def arm(self):
        self.count = (self.count + 1) % 2**32
        self.times[SINCE] = time.monotonic_ns()
        self.words[ARMED] = self.count
        agreed(driver.cuStreamWaitValue32(torch.cuda.current_stream().cuda_stream, self.address, self.count, driver.CUstreamWaitValue_flags.CU_STREAM_WAIT_VALUE_GEQ))

    def fresh(self):
        return self.words[OPEN] != self.count and time.monotonic_ns() - self.times[SINCE] < 5e8 * LIMIT

    def freed(self):
        return self.words[FREED]

    def go(self):
        self.words[OPEN] = self.count

    def close(self):
        self.go()
        self.watch.kill()
        self.watch.wait()
