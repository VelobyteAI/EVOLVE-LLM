import importlib.util
import json
import os
import select
import socket
import sys
import time
import traceback
from array import array

FAILED = 0xFFFFFFFF
LATER = 0x80000000
OPEN = -1
PAUSE = 0.00005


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

    def waiting(self):
        return bool(select.select([self.socket], [], [], PAUSE)[0])

    def reply(self, status, words=()):
        self.socket.sendall(array("I", [status, len(words), *words]).tobytes())


class Text:
    def __init__(self, tokens, chosen):
        self.tokens, self.chosen, self.lost = tokens, chosen, False

    def choice(self, name):
        return self.chosen[name - LATER] if name - LATER < len(self.chosen) else FAILED


EMPTY = Text([], [FAILED])


class Entry:
    def __init__(self, sequence, source, base, keep, tokens, draw, want):
        self.sequence, self.source, self.base, self.keep = sequence, source, base, keep
        self.tokens, self.draw, self.want = tokens, draw, want
        self.skip, self.answer, self.text = len(tokens) + draw - want, [], None

    def ready(self):
        last = self.source == self.sequence and self.keep == len(self.base.tokens) and self.tokens == [LATER + self.keep]
        return last or all(token < LATER or self.base.choice(token) != OPEN for token in self.tokens)

    def start(self, count, length, vocabulary):
        base = self.base = EMPTY if self.base.lost else self.base
        self.tokens = [base.choice(token) if token >= LATER else token for token in self.tokens]
        fed = len(self.tokens) + self.draw
        legal = self.sequence < count and self.keep <= len(base.tokens) and self.keep + fed <= length
        if legal and (self.draw < self.want <= fed or self.want == self.draw == 0) and max(self.tokens) < vocabulary:
            self.text = Text(base.tokens[: self.keep], base.chosen[: self.keep + 1])
        return self.text

    def feed(self, tokens, asked):
        self.text.tokens += tokens
        self.text.chosen += [FAILED] * (len(tokens) - asked) + [OPEN] * asked
        self.tokens, self.skip = self.tokens[len(tokens) :], max(0, self.skip - len(tokens))

    def settle(self):
        self.text.lost = self.keep > 0 and self.base.lost
        self.text.chosen[: self.keep + 1] = self.base.chosen[: self.keep + 1]
        if self.text.tokens[self.keep] == OPEN:
            self.text.tokens[self.keep] = self.base.chosen[self.keep]

    def take(self, chosen):
        if chosen is None or self.text.lost:
            self.text.lost, self.tokens, self.answer = True, [], []
            return
        self.text.chosen[len(self.text.chosen) - len(chosen) :] = chosen
        self.answer += chosen
        if not self.tokens and self.draw:
            self.tokens = self.answer[-1:]
            self.draw -= 1

    def words(self):
        return self.answer if len(self.answer) == self.want else [FAILED] * self.want


def shares(sizes, budget):
    result = [0] * len(sizes)
    for done, row in enumerate(sorted(range(len(sizes)), key=sizes.__getitem__)):
        result[row] = min(sizes[row], budget // (len(sizes) - done))
        budget -= result[row]
    return result


class Sequences:
    def __init__(self, forward, limits, budget, keep, tell):
        self.forward, self.limits, self.budget, self.keep, self.tell = forward, limits, budget, keep, tell
        self.texts = {}
        self.unread = None

    def step(self, mode, batch):
        entries, moves, place = [], [], 0
        while place < len(batch) and batch[place] != FAILED:
            sequence, source, keep, count, draw, want = batch[place : place + 6]
            place += 6 + count
            tokens = batch[place - count : place].tolist()
            entries.append(Entry(sequence, source, self.texts.get(source, EMPTY), keep, tokens, draw, want))
        notes = batch[place + 1 :].tolist()
        for entry in entries:
            size = notes.pop(0) if notes else 0
            entry.settings, notes = notes[:size], notes[size:]
        once = not notes and not any(e.draw for e in entries) and sum(len(e.tokens) for e in entries) <= self.budget
        if not once or not all(entry.ready() for entry in entries):
            self.finish()
        for entry in entries:
            self.texts[entry.sequence] = entry.start(*self.limits) or EMPTY
            if entry.text and entry.keep and entry.source != entry.sequence:
                moves.append((entry.source, entry.sequence, entry.keep))
        self.tend(False, notes)
        pending = [entry for entry in entries if entry.text]
        results = self.launch(mode, moves, pending)
        if self.unread:
            self.finish()
            for entry in pending:
                entry.settle()
        self.unread = mode, entries, pending, notes, results
        self.finish(last=bool(notes) or not callable(results))

    def tend(self, after, notes):
        try:
            return (self.keep(after, notes) if notes and self.keep else None) or []
        except Exception:
            traceback.print_exc()
            return []

    def launch(self, mode, moves, pending):
        sizes = shares([len(entry.tokens) for entry in pending], self.budget)
        rows = [(e.sequence, e.text.tokens, e.tokens[:n], max(0, n - e.skip)) for e, n in zip(pending, sizes)]
        if self.keep:
            rows = [(*row, entry.settings) for row, entry in zip(rows, pending)]
        try:
            results = self.forward(mode, moves, rows) if rows else []
        except Exception:
            traceback.print_exc()
            results = [None] * len(rows)
        for entry, (_, _, tokens, asked, *_) in zip(pending, rows):
            entry.feed(tokens, asked)
        return results

    def look(self):
        mode, entries, pending, notes, results = self.unread
        try:
            results = results() if callable(results) else results
        except Exception:
            traceback.print_exc()
            results = [None] * len(pending)
        if results is None:
            return False
        for entry, chosen in zip(pending, results, strict=True):
            entry.take(chosen)
        pending = [entry for entry in pending if entry.tokens]
        self.unread = (mode, entries, pending, notes, self.launch(mode, [], pending)) if pending else None
        if not pending:
            self.tell([word for entry in entries for word in entry.words()] + self.tend(True, notes))
        return True

    def finish(self, last=True):
        while self.unread and (last or any(entry.tokens or entry.draw for entry in self.unread[2])):
            self.look() or time.sleep(PAUSE)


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
        forward, modes, *more = module.open(config, limits, budget)
    except Exception:
        traceback.print_exc()
        return line.reply(1)
    extras, keep = more or ([], None)
    sequences = Sequences(forward, limits, budget, keep, lambda words: line.reply(0, words))
    line.reply(0, [modes, config.get("draw", 16), 1, *extras])
    while True:
        while sequences.unread and not sequences.look() and not line.waiting():
            pass
        mode, size = line.words(2)
        sequences.step(mode, line.words(size))


if __name__ == "__main__":
    main()
