import importlib.util
import json
import os
import socket
import sys
import traceback
from array import array

FAILED = 0xFFFFFFFF
LATER = 0x80000000
NOTES = {1: 5, 2: 4, 3: 4, 4: 1}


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
    def __init__(self, sequence, tokens, draw, want):
        self.sequence, self.tokens, self.draw = sequence, tokens, draw
        self.want, self.skip, self.answer = want, len(tokens) + draw - want, []

    def advance(self, fed):
        self.tokens, self.skip = self.tokens[fed:], max(0, self.skip - fed)
        if not self.tokens and self.draw:
            self.tokens = self.answer[-1:]
            self.draw -= 1
        return bool(self.tokens)

    def words(self):
        return self.answer if len(self.answer) == self.want else [FAILED] * self.want


def agreed(one, other):
    return next((i for i, (a, b) in enumerate(zip(one, other)) if a != b), min(len(one), len(other)))


def shares(sizes, budget):
    result = [0] * len(sizes)
    for done, row in enumerate(sorted(range(len(sizes)), key=sizes.__getitem__)):
        result[row] = min(sizes[row], budget // (len(sizes) - done))
        budget -= result[row]
    return result


class Sequences:
    def __init__(self, forward, limits, budget, stores=(), carry=None):
        self.forward, self.budget, self.carry = forward, budget, carry
        self.places, self.shelf = {name: places for name, places, _ in stores}, {}
        self.count, self.length, self.vocabulary = limits
        self.history = {}
        self.chosen = {}

    def step(self, mode, batch):
        entries, bases, choices, moves, place, before = [], {}, {}, [], 0, dict(self.history)
        while place < len(batch) and batch[place] != FAILED:
            sequence, source, keep, count, draw, want = batch[place : place + 6]
            place += 6 + count
            tokens = batch[place - count : place].tolist()
            history, chosen = self.history.get(source, []), self.chosen.get(source, {})
            tokens = [chosen.get(token - LATER, FAILED) if token >= LATER else token for token in tokens]
            entries.append(Entry(sequence, tokens, draw, want))
            legal = sequence < self.count and keep <= len(history) and keep + count + draw <= self.length
            if legal and (draw < want <= count + draw or want == draw == 0) and max(tokens) < self.vocabulary:
                bases[sequence] = history[:keep]
                choices[sequence] = chosen if source == sequence else {place: token for place, token in chosen.items() if place <= keep}
                if keep and source != sequence:
                    moves.append((source, sequence, keep))
        notes = batch[place + 1 :].tolist()
        for entry in entries:
            size = notes.pop(0) if notes else 0
            entry.settings, notes, entry.finds = notes[:size], notes[size:], []
            self.history.pop(entry.sequence, None)
            self.chosen.pop(entry.sequence, None)
        self.history.update(bases)
        self.chosen.update(choices)
        for sequence, base in bases.items():
            while choices[sequence] and next(reversed(choices[sequence])) > len(base):
                choices[sequence].popitem()
        pending = [entry for entry in entries if entry.sequence in bases]
        keeps = self.read(notes, entries, before)
        for entry in pending:
            if entry.finds and all(source != entry.sequence for source, _, _ in moves):
                moves = self.reuse(entry, moves)
        while pending:
            pending, moves = self.advance(mode, moves, pending), []
        for query, spot in keeps:
            sequence = entries[query].sequence
            self.store((0, sequence), self.history.get(sequence, []), spot)
        return [word for entry in entries for word in entry.words()]

    def read(self, notes, entries, before):
        keeps = []
        while notes:
            kind, *words = notes[: NOTES.get(notes[0], 0)] or [None]
            if len(words) + 1 != NOTES.get(kind):
                break
            notes = notes[len(words) + 1 :]
            spot = tuple(words[-2:])
            if kind == 1:
                store, place = source = tuple(words[:2])
                self.store(source, self.shelf.get(source, []) if store else before.get(place, []), spot)
            elif kind == 2 and words[0] < len(entries):
                entries[words[0]].finds.append(spot)
            elif kind == 3 and words[0] < len(entries):
                keeps.append((words[0], spot))
        return keeps

    def store(self, source, text, target):
        if text and target[1] < self.places.get(target[0], 0) and self.carried(source, target, len(text)):
            self.shelf[target] = list(text)

    def carried(self, source, target, length):
        try:
            self.carry(source, target, length)
            return True
        except Exception:
            traceback.print_exc()
            self.shelf.pop(target, None)
            return False

    def reuse(self, entry, moves):
        kept = len(self.history[entry.sequence])
        whole = self.history[entry.sequence] + entry.tokens
        most = len(whole) - max(1, entry.want - entry.draw)
        length, spot = max((min(most, agreed(whole, self.shelf.get(spot, []))), spot) for spot in entry.finds)
        if length <= kept:
            return moves
        if not self.carried(spot, (0, entry.sequence), length):
            length = 0
        self.history[entry.sequence], entry.tokens = whole[:length], whole[length:]
        entry.skip += kept - length
        return [move for move in moves if move[1] != entry.sequence]

    def advance(self, mode, moves, pending):
        sizes = shares([len(entry.tokens) for entry in pending], self.budget)
        rows = [(e.sequence, self.history[e.sequence], e.tokens[:n], max(0, n - e.skip)) for e, n in zip(pending, sizes)]
        try:
            results = self.forward(mode, moves, rows)
        except Exception:
            traceback.print_exc()
            results = [None] * len(rows)
        rest = []
        for entry, (_, history, fed, _), chosen in zip(pending, rows, results, strict=True):
            if chosen is None:
                del self.history[entry.sequence], self.chosen[entry.sequence]
                entry.answer = []
                continue
            history += fed
            first = len(history) - len(chosen) + 1
            self.chosen[entry.sequence].update(zip(range(first, len(history) + 1), chosen))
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
        forward, modes, *stores = module.open(config, limits, budget)
    except Exception:
        traceback.print_exc()
        return line.reply(1)
    sequences = Sequences(forward, limits, budget, *stores)
    extras = [limits[0], 0, *(word for store in stores[0] for word in store)] if stores else []
    line.reply(0, [modes, config.get("draw", 16), 1, *extras])
    while True:
        mode, size = line.words(2)
        line.reply(0, sequences.step(mode, line.words(size)))


if __name__ == "__main__":
    main()
