import json
import sys
from math import ceil, log
from os import replace
from time import monotonic

EVERY, WIDER = 0.5, 1.1


class Times:
    def __init__(self):
        self.many = {}

    def add(self, seconds):
        step = ceil(log(max(1.0, 1000 * seconds), WIDER))
        self.many[step] = self.many.get(step, 0) + 1

    def told(self):
        return {str(round(WIDER**step)): self.many[step] for step in sorted(self.many)}


class Counts:
    def __init__(self, path=None, times=False):
        self.path, self.written, self.last = path, 0.0, None
        self.times = dict(round_ms=Times(), unasked_ms=Times()) if times else {}

    def rest(self):
        self.last = None

    def round(self):
        if self.times:
            now = monotonic()
            if self.last is not None:
                self.times["round_ms"].add(now - self.last)
            self.last = now

    def asked(self, stream):
        if self.times and stream.heard and not stream.untold:
            self.times["unasked_ms"].add(monotonic() - stream.heard)

    def due(self):
        return self.path and monotonic() > self.written + EVERY

    def write(self, counted):
        try:
            with open(f"{self.path}.new", "w") as file:
                json.dump(counted | {name: times.told() for name, times in self.times.items()}, file)
            replace(f"{self.path}.new", self.path)
        except OSError as error:
            print(f"the counts cannot be written: {error.strerror}", file=sys.stderr, flush=True)
            self.path = None
        self.written = monotonic()
