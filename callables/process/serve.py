import atexit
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

    def waiting(self):
        return bool(select.select([self.socket], [], [], PAUSE)[0])

    def reply(self, status, words=()):
        self.socket.sendall(array("I", [status, len(words), *words]).tobytes())


class Text:
    def __init__(self, tokens, chosen):
        self.tokens, self.chosen, self.unread, self.lost = tokens, chosen, 0, False

    def known(self):
        return [] if self.lost else self.tokens

    def choice(self, name):
        return self.chosen[name - LATER] if name - LATER < len(self.chosen) else FAILED


EMPTY = Text([], [FAILED])


class Entry:
    def __init__(self, sequence, source, base, keep, tokens, draw, want):
        self.sequence, self.source, self.base, self.keep = sequence, source, base, keep
        self.tokens, self.draw, self.want = tokens, draw, want
        self.skip, self.answer, self.finds, self.text = len(tokens) + draw - want, [], [], None

    def ready(self):
        last = self.source == self.sequence and self.keep == len(self.base.tokens)
        plain = (last or not self.keep) and max(self.tokens, default=0) < LATER
        return not self.base.unread or plain or (last and self.tokens == [LATER + self.keep])

    def start(self, count, length, vocabulary):
        base = self.base = EMPTY if self.base.lost else self.base
        self.tokens = [base.choice(token) if token >= LATER else token for token in self.tokens]
        fed = len(self.tokens) + self.draw
        legal = self.tokens and self.sequence < count and self.keep <= len(base.tokens) and self.keep + fed <= length
        if legal and (self.draw < self.want <= fed or self.want == self.draw == 0) and max(self.tokens) < vocabulary:
            own = self.keep and self.source == self.sequence
            self.text = base if own else Text(base.tokens[: self.keep], base.chosen[: self.keep + 1])

    def cut(self):
        del self.text.tokens[self.keep :], self.text.chosen[self.keep + 1 :]

    def feed(self, tokens, asked):
        self.text.tokens += tokens
        self.text.chosen += [FAILED] * (len(tokens) - asked) + [OPEN] * asked
        self.text.unread, self.end = self.text.unread + 1, len(self.text.tokens)
        self.tokens, self.skip = self.tokens[len(tokens) :], max(0, self.skip - len(tokens))

    def reach(self, length):
        whole, had = self.text.tokens + self.tokens, len(self.text.tokens)
        self.skip += had - length
        self.text.tokens, self.tokens = whole[:length], whole[length:]
        self.text.chosen = self.text.chosen[: length + 1] + [FAILED] * (length - had)
        self.keep = min(self.keep, length)

    def take(self, chosen):
        self.text.unread -= 1
        if chosen is None or self.text.lost:
            return self.lose()
        self.text.chosen[self.end + 1 - len(chosen) : self.end + 1] = chosen
        if self.text.tokens[self.end : self.end + 1] == [OPEN]:
            self.text.tokens[self.end] = chosen[-1]
        self.answer += chosen
        if not self.tokens and self.draw:
            self.tokens = self.answer[-1:]
            self.draw -= 1

    def lose(self):
        self.text.lost, self.tokens, self.answer = True, [], []

    def room(self):
        length = self.text and len(self.text.tokens) + len(self.tokens) + self.draw
        return self.sequence, self.source if self.keep else self.sequence, self.keep if length else 0, length or 0

    def words(self):
        return self.answer if len(self.answer) == self.want else [FAILED] * self.want


def asked(words):
    while words and len(words) >= NOTES.get(words[0], len(words) + 1):
        size = NOTES[words[0]]
        if size > 1:
            yield words[:size]
        words = words[size:]


def shares(sizes, budget):
    result = [0] * len(sizes)
    for done, row in enumerate(sorted(range(len(sizes)), key=sizes.__getitem__)):
        result[row] = min(sizes[row], budget // (len(sizes) - done))
        budget -= result[row]
    return result


class Sequences:
    def __init__(self, forward, limits, budget, tell, stores=(), carry=None, memory=None):
        self.forward, self.limits, self.budget, self.tell, self.carry = forward, limits, budget, tell, carry
        self.places, self.shelf = {name: places for name, places, _ in stores}, {}
        self.texts = {}
        self.unread = None
        *_, self.rows, self.hold = memory or (None, None)
        self.made = self.full = 0
        if any(self.places.values()):
            atexit.register(self.count)

    def count(self):
        print(f"stores: {self.made} copies made, {self.full} not made for lack of room", flush=True)

    def step(self, mode, batch):
        entries, given, place = [], [], 0
        while place < len(batch) and batch[place] != FAILED:
            sequence, source, keep, count, draw, want = batch[place : place + 6]
            place += 6 + count
            if not count and not entries:
                given.append(sequence)
                continue
            tokens = batch[place - count : place].tolist()
            entries.append(Entry(sequence, source, self.texts.get(source, EMPTY), keep, tokens, draw, want))
        words = batch[place + 1 :].tolist()
        named = [None] * len(given) + entries
        for entry in named:
            size = words[0] if words else 0
            own, words = words[1 : 1 + size], words[1 + size :]
            if entry:
                entry.settings = own
        notes = list(asked(words))
        once = not notes and not any(e.draw for e in entries) and sum(len(e.tokens) for e in entries) <= self.budget
        once = once and len(entries) <= (self.rows or len(entries))
        if not once or not all(entry.ready() for entry in entries):
            self.finish()
        keeps = self.read(notes, named)
        for sequence in given:
            self.texts.pop(sequence, None)
        for entry in entries:
            entry.start(*self.limits)
        pending = [entry for entry in entries if entry.text]
        for entry in entries:
            self.texts[entry.sequence] = entry.text or EMPTY
        for entry in pending:
            entry.cut()
        moves = [(entry.source, entry.sequence, entry.keep) for entry in pending if entry.keep and entry.source != entry.sequence]
        loads = []
        for entry in pending:
            if entry.finds and all(source != entry.sequence for source, _, _ in moves):
                length, spot = self.longest(entry)
                if length > entry.keep:
                    loads.append((entry, length, spot, entry.text.chosen))
                    entry.reach(0)
                    moves = [move for move in moves if move[1] != entry.sequence]
        fits = self.fit([(sequence, sequence, 0, 0) for sequence in given] + [entry.room() for entry in entries])
        for entry, length, spot, chosen in loads:
            if fits and self.carried(spot, (0, entry.sequence), length):
                entry.reach(length)
                entry.text.chosen[: len(chosen)] = chosen
        launched = self.launch(mode, [] if self.hold else moves, pending, fits)
        self.finish()
        self.unread = mode, entries, keeps, *launched
        results = launched[-1]
        self.finish(last=bool(notes) or not callable(results))

    def fit(self, texts):
        try:
            self.hold and self.hold(texts)
            return True
        except Exception:
            traceback.print_exc()
            return False

    def read(self, notes, entries):
        keeps = []
        for kind, *words, store, place in notes:
            if kind == 1:
                source = tuple(words)
                text = self.shelf.get(source, []) if words[0] else self.texts.get(words[1], EMPTY).known()
                self.store(source, text, (store, place))
            elif words[0] < len(entries) and (entry := entries[words[0]]):
                keeps.append((entry.sequence, (store, place))) if kind == 3 else entry.finds.append((store, place))
        return keeps

    def store(self, source, text, target):
        if text and target[1] < self.places.get(target[0], 0) and self.carried(source, target, len(text)):
            self.shelf[target] = list(text)
            self.made += 1

    def carried(self, source, target, length):
        try:
            if self.carry(source, target, length) is not False:
                return True
            self.full += 1
        except Exception:
            traceback.print_exc()
        self.shelf.pop(target, None)
        return False

    def longest(self, entry):
        whole = entry.text.tokens + entry.tokens
        most = len(whole) - max(1, entry.want - entry.draw)
        texts = ((os.path.commonprefix([whole, self.shelf.get(spot, [])]), spot) for spot in entry.finds)
        return max((min(most, len(text)), spot) for text, spot in texts)

    def launch(self, mode, moves, pending, fits=True):
        now, rest = pending[: self.rows], pending[self.rows or len(pending) :]
        sizes = shares([len(entry.tokens) for entry in now], self.budget)
        rows = [(e.sequence, e.text.tokens, e.tokens[:n], max(0, n - e.skip), e.settings) for e, n in zip(now, sizes)]
        try:
            results = fits and (self.forward(mode, moves, rows) if rows else [])
        except Exception:
            traceback.print_exc()
            results = False
        for entry, (_, _, tokens, wanted, _) in zip(now, rows):
            entry.feed(tokens, wanted)
        return now, rest, results

    def look(self):
        mode, entries, keeps, now, rest, results = self.unread
        try:
            results = results() if callable(results) else results
        except Exception:
            traceback.print_exc()
            results = False
        if results is None:
            return False
        raised = results is False
        for entry, chosen in zip(now, results or [None] * len(now), strict=True):
            entry.take(chosen)
        for entry in rest if raised else []:
            entry.lose()
        pending = [entry for entry in rest + now if entry.tokens]
        self.unread = (mode, entries, keeps, *self.launch(mode, [], pending)) if pending else None
        if not pending:
            for sequence, spot in keeps:
                self.store((0, sequence), self.texts[sequence].known(), spot)
            self.tell(raised, [] if raised else [word for entry in entries for word in entry.words()])
        return True

    def finish(self, last=True):
        while self.unread and (last or self.unread[4] or any(entry.tokens or entry.draw for entry in self.unread[3])):
            self.look() or time.sleep(PAUSE)


def main():
    line = Line()
    *limits, size = line.words(4)
    config = json.loads(line.read(size))
    budget = config.get("budget", max(2048, limits[0]))
    try:
        if budget < min(limits[0], config.get("rows", limits[0])):
            raise ValueError("budget is smaller than the number of rows in a call")
        spec = importlib.util.spec_from_file_location("computation", sys.argv[1])
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        forward, modes, *stores = module.open(config, limits, budget)
    except Exception:
        traceback.print_exc()
        return line.reply(1)
    sequences = Sequences(forward, limits, budget, line.reply, *stores)
    menu = json.dumps(module.MENU).encode() if config.get("menu", True) and hasattr(module, "MENU") else b""
    extras = [limits[0], 256 if menu else 0, len(menu), *menu, *(word for store in stores[:1] for word in sum(store, ()))]
    whole, step = stores[2][:2] if stores[2:] else (min(limits[0] * limits[1], FAILED), 1)
    line.reply(0, [modes, config.get("draw", 16), 3, whole, step, *extras])
    while True:
        while sequences.unread and not sequences.look() and not line.waiting():
            pass
        mode, size = line.words(2)
        sequences.step(mode, line.words(size))


if __name__ == "__main__":
    main()
