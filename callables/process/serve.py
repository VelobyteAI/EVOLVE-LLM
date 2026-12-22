import importlib.util
import json
import os
import socket
import sys
import traceback
from array import array

FAILED = 0xFFFFFFFF


class Line:
    def __init__(self):
        self.socket = socket.socket(fileno=os.dup(0))
        os.dup2(os.open(os.devnull, os.O_RDONLY), 0)

    def read(self, count):
        data = bytearray(count)
        view = memoryview(data)
        while view:
            got = self.socket.recv_into(view)
            if not got:
                sys.exit(0)
            view = view[got:]
        return bytes(data)

    def words(self, count):
        return array("I", self.read(4 * count))

    def reply(self, status, words=()):
        self.socket.sendall(array("I", [status, len(words), *words]).tobytes())


class Entry:
    def __init__(self, sequence, tokens, draw):
        self.sequence, self.tokens, self.draw = sequence, tokens, draw
        self.total, self.answer = len(tokens) + draw, []

    def advance(self, fed):
        self.tokens = self.tokens[fed:]
        if not self.tokens and self.draw:
            self.tokens = self.answer[-1:]
            self.draw -= 1
        return bool(self.tokens)

    def words(self):
        return self.answer if len(self.answer) == self.total else [FAILED] * self.total


def shares(sizes, budget):
    result = [0] * len(sizes)
    for done, row in enumerate(sorted(range(len(sizes)), key=sizes.__getitem__)):
        result[row] = min(sizes[row], budget // (len(sizes) - done))
        budget -= result[row]
    return result


class Sequences:
    def __init__(self, forward, limits, budget):
        self.forward, self.budget = forward, budget
        self.count, self.length, self.vocabulary = limits
        self.history = {}

    def step(self, mode, batch):
        entries, bases, moves, place = [], {}, [], 0
        while place < len(batch):
            sequence, source, keep, count, draw = batch[place : place + 5]
            place += 5 + count
            tokens = batch[place - count : place].tolist()
            history = self.history.get(source, [])
            entries.append(Entry(sequence, tokens, draw))
            legal = sequence < self.count and keep <= len(history) and keep + count + draw <= self.length
            if legal and max(tokens) < self.vocabulary:
                bases[sequence] = history[:keep]
                if keep and source != sequence:
                    moves.append((source, sequence, keep))
        for entry in entries:
            self.history.pop(entry.sequence, None)
        self.history.update(bases)
        pending = [entry for entry in entries if entry.sequence in bases]
        while pending:
            pending = self.advance(mode, moves, pending)
            moves = []
        return [word for entry in entries for word in entry.words()]

    def advance(self, mode, moves, pending):
        sizes = shares([len(entry.tokens) for entry in pending], self.budget)
        rows = [(e.sequence, self.history[e.sequence], e.tokens[:size]) for e, size in zip(pending, sizes)]
        try:
            results = self.forward(mode, moves, rows)
        except Exception:
            traceback.print_exc()
            results = [None] * len(rows)
        rest = []
        for entry, (_, history, fed), chosen in zip(pending, rows, results, strict=True):
            if chosen is None:
                del self.history[entry.sequence]
                entry.answer = []
                continue
            history += fed
            entry.answer += chosen
            if entry.advance(len(fed)):
                rest.append(entry)
        return rest


def main():
    line = Line()
    *limits, size = line.words(4)
    config = json.loads(line.read(size))
    budget = config.get("budget", max(2048, limits[0]))
    try:
        if budget < limits[0]:
            raise ValueError("budget is smaller than the number of sequences")
        spec = importlib.util.spec_from_file_location("computation", sys.argv[1])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        forward, modes = module.open(config, limits, budget)
    except Exception:
        traceback.print_exc()
        line.reply(1)
        sys.exit(1)
    sequences = Sequences(forward, limits, budget)
    line.reply(0, [modes, config.get("draw", 16)])
    while True:
        mode, size = line.words(2)
        line.reply(0, sequences.step(mode, line.words(size)))


if __name__ == "__main__":
    main()
