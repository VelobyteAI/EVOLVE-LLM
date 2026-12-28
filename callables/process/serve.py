import atexit
import ctypes
import importlib.util
import json
import os
import select
import signal
import socket
import stat
import sys
import threading
import time
from array import array
from contextlib import contextmanager, suppress
from itertools import count

from errors import SHOWN, tell

FAILED = 0xFFFFFFFF
AGAIN = 0xFFFFFFFE
LATER = 0x80000000
OPEN = -1
PAUSE = 0.00002
HEED = 8
TIMER_SLACK = 29
REPORT, NOTES = 4094, {1: 5, 2: 4, 3: 4, 4: 1}
OURS = {"command", "budget", "draw", "menu", "pass_seconds"}


class Gone(Exception):
    pass


class Refused(Exception):
    pass


class Broken(Exception):
    pass


@contextmanager
def failing():
    try:
        yield
    except Exception as error:
        raise Broken(f"the model fails: {error}") from error


def nothing():
    return []


nothing.ready = lambda: True


def settled(results):
    while callable(results):
        answers = results()
        if answers is not None:
            return answers
        time.sleep(PAUSE)
    return results


class Line:
    def __init__(self, end, door=None):
        self.socket, self.door = end, door

    def read(self, count):
        data = bytearray(count)
        view = memoryview(data)
        while view:
            try:
                got = self.socket.recv_into(view)
            except ConnectionResetError:
                got = 0
            if not got:
                raise Gone
            view = view[got:]
        return bytes(data)

    def words(self, count):
        return array("I", self.read(4 * count))

    def waiting(self, pause=None):
        ready = select.select([end for end in (self.socket, self.door) if end], [], [], pause)[0]
        if ready == [self.door]:
            self.door.accept()[0].close()
        return self.socket in ready

    def reply(self, status, words=()):
        with suppress(BrokenPipeError, ConnectionResetError):
            self.socket.sendall(array("I", [status, len(words), *words]).tobytes())


class Text:
    def __init__(self, tokens, chosen, waited=None, kind=None):
        self.tokens, self.chosen, self.unread, self.lost, self.waited = tokens, chosen, 0, False, waited
        self.settled = len(tokens)
        self.kind = kind

    def known(self):
        return [] if self.lost else self.tokens

    def choice(self, name):
        if name - LATER < len(self.chosen):
            return self.chosen[name - LATER]
        return FAILED if self.waited is None else AGAIN


EMPTY = Text([], [FAILED])


def row(draws, sequence, text, tokens, want, settings, draw):
    return (sequence, text, tokens, want, settings, *([draw] if draws else []))


class Entry:
    def __init__(self, sequence, source, base, keep, tokens, draw, want):
        self.sequence, self.source, self.base, self.keep = sequence, source, base, keep
        self.tokens, self.draw, self.want = tokens, draw, want
        self.skip, self.answer, self.finds, self.text = len(tokens) + draw - want, [], [], None
        self.early, self.left, self.guess, self.settings, self.kind, self.why = False, EMPTY, None, [], None, None

    def leans(self):
        return self.keep and self.base.unread and (self.source == self.sequence or self.keep > self.base.settled)

    def ready(self):
        if self.keep and self.base.kind != self.kind:
            return False
        last = self.source == self.sequence and self.keep == len(self.base.tokens)
        plain = (last or not self.leans()) and max(self.tokens, default=0) < LATER
        return not self.base.unread or plain or (last and self.tokens == [LATER + self.keep])

    def told(self):
        return [self.base.choice(token) if LATER <= token < AGAIN else token for token in self.tokens]

    def turn(self, texts):
        base = self.base
        if not self.keep or base.kind == self.kind or base.lost or self.keep > len(base.tokens):
            return
        tokens = self.told()
        if max(tokens, default=LATER) >= LATER:
            return
        whole = base.tokens[: self.keep] + tokens
        most = len(whole) - max(1, self.want - self.draw)
        found = ((len(os.path.commonprefix([whole[:most], text.tokens])), sequence) for sequence, text in texts.items() if text.kind == self.kind and not text.lost)
        keep, source = max(found, default=(0, 0))
        self.skip += self.keep - keep
        self.source, self.base = (source, texts[source]) if keep else (self.sequence, EMPTY)
        self.keep, self.tokens = keep, whole[keep:]

    def objection(self, given, asked, count, length, vocabulary):
        base, fed = self.base, len(self.tokens) + self.draw
        kept = f"of sequence {self.source}, which has {len(base.tokens)} tokens"
        if self.sequence >= count:
            return f"there are {count} sequences"
        if not self.tokens:
            return "it brings no token"
        if self.keep > len(base.tokens):
            return f"it keeps {self.keep} {kept}" + " since it was lost" * given.lost
        if self.keep + fed > length:
            return f"it would have {self.keep + fed} tokens of at most {length}"
        if not (self.draw < self.want <= fed or self.want == self.draw == 0):
            return f"it wants {self.want} answers and draws {self.draw} with {len(self.tokens)} tokens"
        if unknown := [name - LATER for name, token in zip(asked, self.tokens, strict=True) if token == FAILED != name]:
            place = unknown[0]
            return f"it names the answer after {place} tokens {kept} and {len(base.chosen)} answers" + ", that one unknown" * (place < len(base.chosen))
        return "it has a token outside the vocabulary" if max(self.tokens) >= vocabulary else None

    def start(self, count, length, vocabulary):
        asked, given = self.tokens, self.base
        base = self.base = EMPTY if given.lost else given
        self.tokens = self.told()
        self.early = AGAIN in self.tokens
        if self.early:
            self.left = base if self.source == self.sequence and base.waited is not None else Text([], [AGAIN], self.settings)
        self.why = self.objection(given, asked, count, length, vocabulary)
        if not self.why and not self.early:
            own = self.keep and self.source == self.sequence
            self.text = base if own else Text(base.tokens[: self.keep], base.chosen[: self.keep + 1], kind=self.kind)

    def resume(self, old):
        if not self.keep and old.waited == self.settings and not old.unread:
            most = len(self.tokens) - max(1, self.want - self.draw)
            self.keep = len(os.path.commonprefix([old.tokens, self.tokens[:most]]))
            if self.keep:
                self.source, self.base, self.tokens = self.sequence, old, self.tokens[self.keep :]
                self.skip -= self.keep

    def cut(self):
        self.text.waited = None
        del self.text.tokens[self.keep :], self.text.chosen[self.keep + 1 :]

    def feed(self, tokens, asked, drawn=0):
        if not self.text.unread:
            self.text.settled = len(self.text.tokens)
        self.text.tokens += tokens + [OPEN] * drawn
        self.text.chosen += [FAILED] * (len(tokens) + drawn - asked) + [OPEN] * asked
        self.drawn, self.draw = drawn, self.draw - drawn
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
            return self.lose("its text was lost while it was computed" if self.text.lost else "the model gave it no answer")
        if chosen is False or self.text.waited is not None:
            return self.wait()
        self.text.chosen[self.end + 1 - len(chosen) : self.end + 1] = chosen
        for place in range(self.end - self.drawn, min(self.end + 1, len(self.text.tokens))):
            if self.text.tokens[place] == OPEN:
                self.text.tokens[place] = self.text.chosen[place]
        self.answer += chosen
        if not self.tokens and self.draw:
            self.tokens = self.answer[-1:]
            self.draw -= 1

    def lose(self, why):
        self.why = why
        self.text.lost, self.text.waited, self.tokens, self.answer = True, None, [], []

    def wait(self):
        if OPEN in self.text.tokens[self.end - 1 :]:
            del self.text.tokens[self.text.tokens.index(OPEN, self.end - 1) :]
        self.text.chosen = [AGAIN] * (len(self.text.tokens) + 1)
        self.text.waited, self.early, self.tokens, self.draw = self.settings, True, [], 0

    def room(self):
        if not self.text:
            return self.sequence, self.sequence, len(self.left.tokens), len(self.left.tokens)
        length = len(self.text.tokens) + len(self.tokens) + self.draw
        return self.sequence, self.source if self.keep else self.sequence, self.keep, length

    def words(self):
        return self.answer if len(self.answer) == self.want else [AGAIN if self.early else FAILED] * self.want

    def refusal(self):
        why = self.why or (len(self.answer) != self.want and f"{len(self.answer)} of {self.want} answers came")
        if why and not self.early:
            return f"the entry for sequence {self.sequence}, from {self.keep} tokens of sequence {self.source}, fails: {why}"


def guessed(entries, given):
    report = []
    for query, entry in enumerate(entries, given):
        start, tokens = entry.guess or (0, [])
        if tokens and entry.answer and len(entry.answer) == entry.want and len(report) + 4 + len(tokens) <= REPORT:
            report += [5, query, start, len(tokens), *tokens]
    return report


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


def compared(menu):
    return {place: json.dumps(setting["form"][0]).encode() if isinstance(setting["form"], list) and setting["form"] else None for place, setting in enumerate(menu.values()) if setting.get("state") == "compared"}


class Call:
    def __init__(self, number, mode, entries, given, keeps, parts):
        self.number, self.mode, self.entries, self.given, self.keeps = number, mode, entries, len(given), keeps
        self.now, self.rest, self.results = parts
        self.writes = {entry.sequence for entry in entries} | set(given)
        self.reads = {entry.source for entry in entries if entry.keep}
        self.needs = {entry.source for entry in entries if entry.leans()}

    def follows(self, other):
        return self.writes & (other.writes | other.reads) or self.needs & other.writes

    def ready(self):
        return self.free() and self.results.ready()

    def free(self):
        return callable(self.results) and hasattr(self.results, "ready")

    def last(self):
        return not self.rest and not any(entry.tokens or entry.draw for entry in self.now)


class Sequences:
    def __init__(self, forward, limits, budget, tell, stores=(), carry=None, memory=None, pulse=lambda: None, kinds=None, draws=False):
        self.pulse, self.kinds, self.draws = pulse, kinds or {}, draws
        self.forward, self.limits, self.budget, self.tell, self.carry = forward, limits, budget, tell, carry
        self.recalls = getattr(carry, "recalls", False)
        self.places, self.shelf = {name: places for name, places, _ in stores}, {}
        self.texts = {}
        self.open, self.numbers, self.told, self.took, self.fresh = [], count(), None, 0.0, False
        *_, self.rows, self.hold = memory or (None, None)
        self.made = self.full = 0
        self.seen = set()

    def kind(self, words):
        if not self.kinds:
            return None
        found = dict(self.kinds)
        while words:
            place, size = words[:2]
            if place in found:
                found[place] = bytes(words[2 : 2 + size])
            words = words[2 + size :]
        return found

    @property
    def unread(self):
        return bool(self.open)

    def step(self, mode, batch):
        self.pulse()
        self.fresh = False
        number = next(self.numbers)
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
                entry.settings, entry.kind = own, self.kind(own)
        notes = list(asked(words))
        once = (self.recalls or not notes) and (self.draws or not any(e.draw for e in entries)) and sum(len(e.tokens) for e in entries) <= self.budget
        once = once and len(entries) <= (self.rows or len(entries))
        waits = {entry.source for entry in entries if not entry.ready()}
        if not once or any(entry.keep and entry.base.kind != entry.kind for entry in entries):
            self.finish()
        else:
            self.finish([call for call in self.open if waits & call.writes])
            for source in {entry.source for entry in entries if entry.leans() and entry.base.unread > 1}:
                self.finish([call for call in self.open if source in call.writes][:-1])
        keeps = self.read(notes, named)
        for sequence in given:
            self.texts.pop(sequence, None)
        for entry in entries:
            entry.turn(self.texts)
        for entry in entries:
            if all(other.source != entry.sequence or other is entry for other in entries):
                entry.resume(self.texts.get(entry.sequence, EMPTY))
        for entry in entries:
            entry.start(*self.limits)
        pending = [entry for entry in entries if entry.text]
        for entry in entries:
            self.texts[entry.sequence] = entry.text or entry.left
        for entry in pending:
            entry.cut()
        call = Call(number, mode, entries, given, keeps, ((), (), None))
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
        call.now, call.rest, call.results = self.launch(mode, [] if self.hold else moves, pending, fits)
        if not call.free() or not all(other.free() for other in self.open):
            self.finish()
        self.open.append(call)
        while call in self.open and not call.last():
            self.advance(call) or time.sleep(PAUSE)
        if notes and not self.recalls or not callable(call.results):
            self.finish()

    def fit(self, texts):
        if not self.hold:
            return True
        self.seen.update(sequence for sequence, *_ in texts)
        try:
            self.hold(texts)
            return True
        except Exception as error:
            tell(error)
            return False

    def read(self, notes, entries):
        keeps = []
        for kind, *words, store, place in notes:
            if self.recalls:
                if kind == 1 and not words[0] and place < self.places.get(store, 0):
                    if self.carried((0, words[1]), (store, place), len(self.texts.get(words[1], EMPTY).known())):
                        self.shelf[store, place] = EMPTY
                        self.made += 1
            elif kind == 1:
                source = tuple(words)
                self.store(source, self.shelf.get(source, EMPTY) if words[0] else self.texts.get(words[1], EMPTY), (store, place))
            elif words[0] < len(entries) and (entry := entries[words[0]]):
                keeps.append((entry.sequence, (store, place))) if kind == 3 else entry.finds.append((store, place))
        return keeps

    def store(self, source, text, target):
        tokens = text.known()
        if tokens and target[1] < self.places.get(target[0], 0) and self.carried(source, target, len(tokens)):
            self.shelf[target] = Text(list(tokens), [], kind=text.kind)
            self.made += 1

    def carried(self, source, target, length):
        try:
            if self.carry(source, target, length) is not False:
                return True
            self.full += 1
        except Exception as error:
            tell(error)
        self.shelf.pop(target, None)
        return False

    def longest(self, entry):
        whole = entry.text.tokens + entry.tokens
        most = len(whole) - max(1, entry.want - entry.draw)
        texts = ((self.shelf.get(spot, EMPTY), spot) for spot in entry.finds)
        return max((min(most, len(os.path.commonprefix([whole, text.tokens]))) if text.kind == entry.kind else 0, spot) for text, spot in texts)

    def launch(self, mode, moves, pending, fits=True):
        now, rest = pending[: self.rows], pending[self.rows or len(pending) :]
        sizes = shares([len(entry.tokens) for entry in now], self.budget)
        drawn = [e.draw if self.draws and n == len(e.tokens) else 0 for e, n in zip(now, sizes)]
        rows = [row(self.draws, e.sequence, e.text.tokens, e.tokens[:n], max(0, n + d - e.skip), e.settings, d) for e, n, d in zip(now, sizes, drawn)]
        try:
            results = fits and (self.forward(mode, moves, rows) if rows else nothing)
        except Exception as error:
            tell(error)
            results = False
        for entry, (_, _, tokens, wanted, *_), more in zip(now, rows, drawn):
            entry.feed(tokens, wanted, more)
        return now, rest, results

    def look(self):
        if self.give():
            return True
        oldest, begun = self.open[0], time.monotonic()
        if self.advance(oldest):
            return True
        self.took = time.monotonic() - begun if oldest.free() else 0.0
        return self.give()

    def pause(self):
        told, self.fresh = self.fresh or self.look(), False
        return self.took / HEED if told else PAUSE

    def give(self):
        for place, call in enumerate(self.open):
            if call.ready() and not any(call.follows(other) for other in self.open[:place]):
                return self.advance(call)
        return False

    def advance(self, call):
        now, rest, results = call.now, call.rest, call.results
        try:
            results = results() if callable(results) else results
        except Exception as error:
            tell(error)
            results = False
        if results is None:
            return False
        self.pulse()
        raised = results is False
        guesses = getattr(call.results, "guesses", {})
        for row, (entry, chosen) in enumerate(zip(now, results or [None] * len(now), strict=True)):
            entry.take(chosen)
            entry.guess = guesses.get(row)
        for entry in rest if raised else []:
            entry.lose("the call failed")
        pending = [entry for entry in rest + now if entry.tokens]
        if pending:
            call.now, call.rest, call.results = self.launch(call.mode, [], pending)
            return True
        self.open.remove(call)
        for sequence, spot in call.keeps:
            self.store((0, sequence), self.texts[sequence], spot)
        self.told, self.fresh = call.number, True
        for refusal in filter(None, [] if raised else [entry.refusal() for entry in call.entries]):
            print(f"call {call.number}: {refusal}", file=sys.stderr, flush=True)
        self.tell(raised, [] if raised else [word for entry in call.entries for word in entry.words()] + guessed(call.entries, call.given))
        return True

    def finish(self, calls=None):
        wanted = self.open[:] if calls is None else calls
        while any(call in self.open for call in wanted):
            self.look() or time.sleep(PAUSE)

    def leave(self):
        for call in self.open:
            with suppress(Exception):
                settled(call.results)
        for target in list(self.shelf):
            with suppress(Exception):
                self.carry((0, 0), target, 0)
        self.fit([(sequence, sequence, 0, 0) for sequence in self.seen])
        if any(self.places.values()):
            print(f"stores: {self.made} copies made, {self.full} not made for lack of room", flush=True)


class Model:
    def __init__(self, path, name):
        self.path, self.name, self.asked = path, name, None

    def open(self, limits, budget, config):
        own = {key: config[key] for key in config if key not in OURS}
        asked = {"limits": limits, "budget": budget, **own}

        def menued():
            why = not config.get("menu", True) and hasattr(self.module, "needs_menu") and self.module.needs_menu(own)
            if why:
                raise Refused(f'"menu" cannot be false: {why}')

        if self.asked is None:
            if budget < min(limits[0], own.get("rows", limits[0])):
                raise Refused("budget is smaller than the number of rows in a call")
            spec = importlib.util.spec_from_file_location("computation", self.path)
            self.module = importlib.util.module_from_spec(spec)
            with failing():
                sys.path.append(os.path.dirname(os.path.abspath(self.path)))
                spec.loader.exec_module(self.module)
            menued()
            with failing():
                self.forward, self.modes, *self.stores = self.module.open({**own, "store": self.name}, limits, budget)
            self.asked = asked
            return
        other = [f"{key} {json.dumps(asked.get(key))}, open with {json.dumps(self.asked.get(key))}"
                 for key in {**self.asked, **asked} if self.asked.get(key) != asked.get(key)]
        if other:
            raise Refused("; ".join(other))
        menued()
        with failing():
            hold = self.stores[2][3] if self.stores[2:] else lambda texts: None
            hold([(0, 0, 0, 1)])
            if settled(self.forward(0, [], [row(getattr(self.module, "DRAWS", False), 0, [], [0], 1, [], 0)])) == [None]:
                raise ValueError("it has no finite answer any more")
            hold([(0, 0, 0, 0)])


def session(line, model):
    *limits, size = line.words(4)
    config = json.loads(line.read(size))
    budget = config.get("budget", max(2048, limits[0]))
    patience = config.get("pass_seconds", 0)

    def pulse(seconds=patience):
        signal.setitimer(signal.ITIMER_REAL, seconds)

    if model.asked:
        pulse()
    try:
        model.open(limits, budget, config)
    finally:
        pulse(0)
    chosen = config.get("menu", True) and getattr(model.module, "MENU", None) or {}

    def reply(raised, words):
        line.reply(raised, [sequences.told, *words])

    sequences = Sequences(model.forward, limits, budget, reply, *model.stores, pulse=pulse, kinds=compared(chosen), draws=getattr(model.module, "DRAWS", False))
    pulse()
    pulse(0)
    menu = json.dumps(model.module.MENU).encode() if config.get("menu", True) and hasattr(model.module, "MENU") else b""
    extras = [limits[0], getattr(model.module, "SETTINGS", 256) if menu else 0, len(menu), *menu, *(word for store in model.stores[:1] for word in sum(store, ()))]
    whole, step = model.stores[2][:2] if model.stores[2:] else (min(limits[0] * limits[1], FAILED), 1)
    line.reply(0, [model.modes, config.get("draw", 16), 7, whole, step, *extras])
    try:
        while True:
            while sequences.unread and not line.waiting(sequences.pause()):
                pass
            if not sequences.unread:
                pulse(0)
            while not line.waiting():
                pass
            mode, size = line.words(2)
            sequences.step(mode, line.words(size))
    finally:
        pulse()
        sequences.leave()
        pulse(0)


def child(model):
    line = Line(socket.socket(fileno=os.dup(0)))
    os.dup2(os.open(os.devnull, os.O_RDONLY), 0)
    try:
        session(line, model)
    except Gone:
        pass
    except Exception as error:
        tell(error, plain=not model.asked)
        line.reply(1)


def listen(path):
    door = socket.socket(socket.AF_UNIX)
    if os.path.lexists(path):
        if not stat.S_ISSOCK(os.lstat(path).st_mode):
            raise SystemExit(f"{path} is no socket")
        if door.connect_ex(path) == 0:
            raise SystemExit(f"another host listens at {path}")
        os.unlink(path)
    door = socket.socket(socket.AF_UNIX)
    before = os.umask(0o177)
    door.bind(path)
    os.umask(before)
    door.listen()
    return door


def follow():
    while os.read(0, 4096):
        pass
    signal.pthread_kill(threading.main_thread().ident, signal.SIGTERM)


def host(model, path, follows):
    for end in (signal.SIGINT, signal.SIGTERM):
        signal.signal(end, lambda *_: sys.exit(0))
    door = listen(path)
    atexit.register(os.unlink, path)
    if follows:
        threading.Thread(target=follow, daemon=True).start()
    print(f"listening at {path}", flush=True)
    while True:
        relay = door.accept()[0]
        relay.settimeout(1)
        with relay, suppress(OSError):
            for end in socket.recv_fds(relay, 1, 1)[1]:
                with socket.socket(fileno=end) as end:
                    relay.sendall(b"\1")
                    try:
                        session(Line(end, door), model)
                    except Gone:
                        pass
                    except Exception as error:
                        plain = isinstance(error, (Broken, Refused))
                        tell(error, plain)
                        relay.sendall((str(error) if plain else type(error).__name__).encode())
                        if isinstance(error, Broken):
                            sys.exit(1)


def end(code):
    atexit._run_exitfuncs()
    for stream in (sys.stdout, sys.stderr):
        with suppress(Exception):
            stream.flush()
    ctypes.CDLL(None).fflush(None)
    os._exit(code)


def main(path, place=None, follows=None):
    model = Model(path, os.getpid() if place else os.getppid())

    def say(error):
        error and tell(error, plain=not model.asked)

    sys.unraisablehook = lambda left: say(left.exc_value)
    threading.excepthook = lambda left: isinstance(left.exc_value, SystemExit) or say(left.exc_value)
    try:
        ctypes.CDLL(None).prctl(TIMER_SLACK, 1)
        if follows not in (None, "stdin"):
            raise SystemExit("usage: serve.py FILE [SOCKET [stdin]]")
        host(model, place, follows) if place else child(model)
    except SystemExit as left:
        if left.code is None or isinstance(left.code, int):
            end(left.code or 0)
        print("the callable ends the process" if model.asked and not SHOWN else left.code, file=sys.stderr)
        end(1)
    except BaseException as error:
        say(error)
        end(1)
    end(0)


if __name__ == "__main__":
    main(*sys.argv[1:])
