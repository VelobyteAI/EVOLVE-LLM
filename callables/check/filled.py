import contextlib
import io
import sys
import threading
import time
from os.path import abspath, dirname

sys.path.insert(0, f"{dirname(abspath(__file__))}/../vllm")
import filling
from filling import FAILED, LATE, Fillings

QUICK, LONG, BOUND, breaks = 0.5, 20, 7, [8, 8]
held, running, busy, guard = {}, {}, {}, threading.Lock()
together = []


class Matcher:
    def __init__(self, schema):
        self.schema, self.tokens, self.inside, self.running = schema, [], False, running

    def is_terminated(self):
        return False

    def accept_token(self, token):
        self.tokens.append(token)
        return True

    def rollback(self, count):
        del self.tokens[-count:]

    def fill_next_token_bitmask(self, bits, place):
        with guard:
            assert not self.inside, "two jobs use one matcher"
            self.inside = True
            self.running[self.schema] = self.running.get(self.schema, 0) + 1
            together.append(sum(self.running.values()))
        written = tuple(self.tokens)
        if gate := held.get((self.schema, written)) or held.get(self.schema):
            gate.wait(LONG)
        begun, work = time.thread_time(), 1.5 * filling.SLOW if self.schema.startswith("dear") else busy.get(self.schema, 0)
        while time.thread_time() - begun < work:
            pass
        if self.tokens == breaks:
            self.tokens.append("lost")
            raise ValueError("planted")
        if self.schema.startswith("broken"):
            raise ValueError("a word of the client")
        with guard:
            self.inside = False
            self.running[self.schema] -= 1
        bits[place] = self.schema, tuple(self.tokens)


def pool(seconds=60):
    global running
    held.clear()
    busy.clear()
    running = {}
    together.clear()
    return Fillings(lambda count: [None] * count, seconds, lambda matcher: matcher.schema.startswith("free") and matcher.tokens[-1:] != [BOUND])


def row(sequence, schema, *texts, whose=None):
    return sequence, schema, whose or (sequence, schema), lambda: Matcher(schema), [list(text) for text in texts]


rows = {}


def ask(made, *asked, others=False):
    whole = [(sequence, schema, rows.setdefault((id(made), sequence, schema) if not isinstance(whose, str) else whose, object()), make, texts) for sequence, schema, whose, make, texts in asked]
    return made.masks(whole, others)


def until(made, *asked):
    end = time.monotonic() + LONG
    while LATE in (answers := ask(made, *asked)):
        assert time.monotonic() < end, "a filling that takes no longer never gets done"
        time.sleep(0.002)
    return answers


def right(asked, got):
    return got == [(asked[1], tuple(text)) for text in asked[4]]


def passes(made, *schemas):
    for at, schema in enumerate(schemas):
        assert right(row(900 + at, schema, []), until(made, row(900 + at, schema, []))[0])


def soon(what, limit=LONG):
    end = time.monotonic() + limit
    while not what():
        assert time.monotonic() < end, "what was let go never ends"
        time.sleep(0.002)


def helpers():
    return threading.active_count()


made = pool()
passes(made, "a")
gate = held["b"] = threading.Event()
begun = time.monotonic()
slow, usual = ask(made, row(1, "b", [5]), row(2, "a", [6], [6, 7]))
assert slow is LATE and right(row(2, "a", [6], [6, 7]), usual) and time.monotonic() - begun < QUICK, "a filling that takes long holds up the others"
for n in range(30):
    slow, usual = ask(made, row(1, "b", [5]), row(2, "a", [6] * n))
    assert slow is LATE and (usual is LATE or right(row(2, "a", [6] * n), usual))
gate.set()
assert right(row(1, "b", [5]), until(made, row(1, "b", [5]))[0]), "a reply is another one after a filling that took long"

made, usual, filling.MORE = pool(), filling.MORE, LONG
passes(made, "a")
begun = time.monotonic()
gate = held["a", (1, 2)] = threading.Event()
assert ask(made, row(1, "a", [1, 2]))[0] is LATE
other = until(made, row(1, "a", [3, 4], whose="another"))[0]
kept = list(other)
assert right(row(1, "a", [3, 4]), other), "a sequence used again gets the mask of the text before"
more = until(made, row(1, "a", [3, 4, 5], whose="another"))[0]
gate.set()
soon(lambda: not sum(running.values()))
assert time.monotonic() - begun < LONG / 2 and other == kept and right(row(1, "a", [3, 4, 5]), more) and right(row(1, "a", [3, 4, 5, 6]), until(made, row(1, "a", [3, 4, 5, 6], whose="another"))[0]), "a filling that ends late changes another text's mask"

made = pool()
passes(made, "a")
gate = held["a", (1, 2)] = threading.Event()
assert ask(made, row(1, "a", [1, 2]))[0] is LATE
guess = until(made, row(1, "a", [1, 2, 3]))[0]
assert right(row(1, "a", [1, 2, 3]), guess), "the same request with another text gets a wrong mask"
gate.set()
filling.MORE = usual

made = pool()
passes(made, "a", "b")
assert right(row(1, "b", [1]), until(made, row(1, "b", [1]))[0]) and right(row(1, "a", [1]), until(made, row(1, "a", [1]))[0]), "a sequence used again gets the mask of another schema"
gate = held["b"] = threading.Event()
assert ask(made, row(1, "b", [1]))[0] is LATE
assert right(row(1, "a", [1]), until(made, row(1, "a", [1]))[0]), "a sequence used again waits for the schema before"
gate.set()

made = pool()
passes(made, "a", "b", "c")
usual, filling.MORE, filling.CALL = (filling.MORE, filling.CALL), LONG, LONG
held["x"] = threading.Event()
timer = threading.Timer(1, held["x"].set)
timer.start()
begun, got = time.monotonic(), []
quick = Matcher.fill_next_token_bitmask
Matcher.fill_next_token_bitmask = lambda self, *given: (got.append((self.schema, time.monotonic() - begun)), quick(self, *given))[1]
ask(made, row(1, "x", [1]), row(2, "a", [1]))
timer.join()
Matcher.fill_next_token_bitmask = quick
assert [schema for schema, _ in got] == ["a", "x"], "a new schema goes before one that is known"
filling.MORE, filling.CALL = usual[0], 1
gate = held["b"] = held["c"] = threading.Event()
slow, third, other = ask(made, row(1, "b", [2]), row(4, "c", [2]), row(2, "a", [2]))
assert slow is third is LATE and right(row(2, "a", [2]), other), "a known schema that turns slow holds up another in its call"
many = ask(made, *(row(10 + n, "b", [n]) for n in range(9)), row(3, "a", [3]))
assert set(map(id, many[:9])) == {id(LATE)} and right(row(3, "a", [3]), many[9]), "many rows of one schema that turns slow take all helpers"
filling.CALL = usual[1]
gate.set()

made, before = pool(), helpers()
passes(made, "a")
for n in range(100):
    held[f"n{n}"] = threading.Event()
    assert ask(made, row(1, f"n{n}", [n]))[0] is LATE
    assert right(row(2, "a", [n]), until(made, row(2, "a", [n]))[0]), "one that sends and leaves again and again stops the others"
assert helpers() == before and sum(running.values()) == 1 and len(made.trials) <= 1 and len(made.passed) == 0, f"what was left behind goes on, or stays in the queue: {helpers() - before} {running} {made.trials} {made.passed}"
for gate in list(held.values()):
    gate.set()
assert right(row(3, "new", [1]), until(made, row(3, "new", [1]))[0]), "a new schema never gets its turn"

made = pool()
passes(made, "a", "b", "c")
for name in "ab":
    held[name] = threading.Event()
held["x"] = threading.Event()
assert set(ask(made, row(1, "a", [1]), row(2, "b", [1]), row(3, "x", [1]))) == {LATE}
assert right(row(4, "c", [1]), until(made, row(4, "c", [1]))[0]), "two known schemas that turn slow and a new one stop a third"
for gate in list(held.values()):
    gate.set()

made = pool()
held["new"] = threading.Event()
assert set(ask(made, *(row(n, "new", [n]) for n in range(9)))) == {LATE} and running["new"] == 1, "more than one filling runs for a schema that nobody knows"
held["new"].set()
assert all(right(row(n, "new", [n]), got) for n, got in enumerate(until(made, *(row(n, "new", [n]) for n in range(9)))))

made = pool()
assert right(row(1, "dear", [1]), until(made, row(1, "dear", [1]))[0])
passes(made, "a")
together.clear()
asked = [row(10 + n, "dear", [n]) for n in range(6)]
gate, usual, filling.CALL = held.setdefault("dear", threading.Event()), filling.CALL, LONG
begun = time.monotonic()
assert set(ask(made, *asked, others=True)) == {LATE} and time.monotonic() - begun < QUICK, "a call waits for a schema that is known to be slow"
filling.CALL = usual
gate.set()
assert right(row(20, "young", [1]), until(made, row(20, "young", [1]))[0])
assert sum(1 for job in made.trials.get("dear", {})) >= 3, "a new schema waits behind a slow one"
assert all(right(one, got) for one, got in zip(asked, until(made, *asked))) and max(together) == 1, "slow schemas take more than one helper"
names = [f"dear{n}" for n in range(6)]
assert all(right(row(0, name, [1]), until(made, row(0, name, [1]))[0]) for name in names)
ask(made, *(row(40 + n, name, [2]) for n, name in enumerate(names)))
assert right(row(30, "turns", [1]), until(made, row(30, "turns", [1]))[0]) and len(made.trials) >= 4, "a new schema waits behind several slow ones"

made, waits = pool(), []
passes(made, "a", "b")
wait = made.finished.wait
made.finished.wait = lambda *limit: (waits.append({job.schema for job in made.awaited}), wait(*limit))[1]
gate = held["b"] = threading.Event()
for n in range(200):
    if n == 1:
        soon(lambda: running.get("b"))
        waits.clear()
    slow, _ = ask(made, row(1, "b", [5]), row(2, "a", [n]))
    assert slow is LATE
assert waits and set().union(*waits) == {"a"}, f"a call waits again for a filling that takes long: {waits}"
gate.set()
assert right(row(1, "b", [5]), until(made, row(1, "b", [5]))[0])
waits.clear()
assert set(ask(made, row(3, "young", [1]), others=True)) <= {LATE} and not waits, "a call waits for a schema that nobody knows"
held["old"] = threading.Event()
assert ask(made, row(4, "old", [1])) == [LATE] and {"old"} in waits, "a call in which nothing can go on comes back at once"
held["old"].set()
for schema in ("alone", "beside", "first", "second"):
    held[schema] = threading.Event()
filling.ALONE, usual = LONG, filling.ALONE
timer = threading.Timer(0.5, held["alone"].set)
timer.start()
assert right(row(5, "alone", [1]), ask(made, row(5, "alone", [1]))[0]), "a call that is alone does not wait for a mask that comes a little later"
begun = time.monotonic()
assert ask(made, row(6, "beside", [1]), others=True) == [LATE] and time.monotonic() - begun < QUICK, "a call with other rows waits as long as one that is alone"
held["beside"].set()
until(made, row(6, "beside", [1]))
filling.CALL, before = 0.2, filling.CALL
timer = threading.Timer(0.1, held["first"].set)
timer.start()
begun = time.monotonic()
got = ask(made, row(7, "first", [1]), row(8, "second", [1]))
assert right(row(7, "first", [1]), got[0]) and got[1] is LATE and time.monotonic() - begun < 2, "a call that has a mask goes on waiting as if it had none"
filling.ALONE, filling.CALL = usual, before
held["second"].set()

most = 4 * filling.CALL
for n in range(5):
    busy[f"m{n}"] = most
    assert right(row(n, f"m{n}", [1]), until(made, row(n, f"m{n}", [1]))[0])
together.clear()
waits.clear()
until(made, *(row(n, f"m{n}", [1, 2]) for n in range(5)), row(9, "a", [1, 2]))
assert max(together) <= 2 and set().union(*waits) <= {"a"} | {f"m{n}" for n in range(5)}, "schemas that were not quick take more than one helper"
del busy["m0"]
assert right(row(0, "m0", [1, 2, 3]), until(made, row(0, "m0", [1, 2, 3]))[0])
until(made, row(0, "m0", [1, 2, 3, 4]))
waits.clear()
ask(made, *(row(20 + n, "m0", [n]) for n in range(200)), others=True)
assert {"m0"} in waits, "a schema that is quick again is not waited for"
busy["once"] = 1.5 * filling.SLOW
until(made, row(0, "once", [1]))
del busy["once"]
until(made, row(0, "once", [1, 2]))
waits.clear()
ask(made, *(row(20 + n, "once", [n]) for n in range(200)), others=True)
assert not waits, "a schema that was very slow once is trusted at once"
passes(made)
soon(lambda: not made.passed and not made.trials and not made.running)
filling.SLOW, usual = LONG, filling.SLOW
made.known["once"] = filling.AGAIN, 0
text = [1, 2]


def fill(count, work=0):
    busy["once"] = work
    for _ in range(count):
        text.append(3)
        assert right(row(0, "once", text), until(made, row(0, "once", text))[0])


fill(filling.AGAIN - 1)
assert not made.quick("once"), "a schema that was very slow is trusted too soon"
fill(1, 3 * filling.CALL)
fill(filling.AGAIN - 1)
assert not made.quick("once"), "fillings that were not quick count for a schema that was very slow"
fill(1)
assert made.quick("once"), "a schema that was very slow once is on trial for good"
filling.SLOW = usual

made = pool()
passes(made, "a")
assert right(row(1, "a", [8]), until(made, row(1, "a", [8]))[0])
gate = held["a", (8, 8)] = threading.Event()
assert ask(made, row(1, "a", [8, 8]))[0] is LATE
gate.set()
soon(lambda: not made.running)
assert right(row(1, "a", [8, 8, 9]), until(made, row(1, "a", [8, 8, 9]))[0]), "a matcher is used again after an error, and its mask is a wrong one"

made = pool()
passes(made, "a", "middling")
made.known.update(marked=(filling.AGAIN, 0), middling=(0, LONG))
order, quick = [], Matcher.fill_next_token_bitmask
Matcher.fill_next_token_bitmask = lambda self, *given: (order.append(self.schema), quick(self, *given))[1]
held["blocks"] = threading.Event()
ask(made, row(1, "blocks", [1]))
soon(lambda: running.get("blocks"))
asked = [row(2, "marked", [2]), row(3, "middling", [2]), row(4, "young", [2])]
ask(made, *asked)
held["blocks"].set()
until(made, *asked)
Matcher.fill_next_token_bitmask = quick
assert order == ["blocks", "young", "middling", "marked"], f"the schemas on trial come in a wrong order: {order}"

for lead in (0, 1, 2 * filling.AGAIN):
    made = pool()
    passes(made, "a")
    names = [f"free{n}" for n in range(filling.HELPERS)]
    for n in range(1, lead + 1):
        until(made, *(row(at, name, [1] * n) for at, name in enumerate(names)))
    assert not set(names) & set(made.known), "a rule's free text counts towards its trial"
    asked = [row(at, name, [1] * lead + [BOUND]) for at, name in enumerate(names)]
    for name in names:
        held[name] = threading.Event()
    assert set(ask(made, *asked, others=True)) == {LATE}
    soon(lambda: any(running.get(name) for name in names))
    for n in range(10):
        assert set(ask(made, *asked, others=True)) == {LATE}
        assert right(row(9, "a", [n]), until(made, row(9, "a", [n]))[0])
    assert sum(running.get(name, 0) for name in names) == 1, "rules on trial take more than one helper once their free text ends"
    for name in names:
        held[name].set()
    assert all(right(one, got) for one, got in zip(asked, until(made, *asked))) and max(together) <= 2, "a mask that was put off is a wrong one"
    assert all(map(made.quick, names)), "a rule stays on trial after its real part was quick"

made = pool()
until(made, row(1, "free", [1]))
held["young"] = threading.Event()
ask(made, row(2, "young", [1]))
soon(lambda: running.get("young"))
assert right(row(1, "free", [1, 2]), until(made, row(1, "free", [1, 2]))[0]), "free text waits for a rule on trial"
held["young"].set()
until(made, row(2, "young", [1]))
busy["free"] = 2 * filling.CALL
until(made, row(1, "free", [1, 2, 3]))
assert not made.ready(made.replies[1].job), "free text whose fillings are not quick is trusted"
made.known["free"], busy["free"] = (filling.AGAIN, 0), 0
for n in range(2 * filling.AGAIN):
    until(made, row(1, "free", [1] * (n + 5)))
assert made.known["free"][0] == filling.AGAIN, "free text pays for a filling that was slow"

made, said = pool(seconds=0.3), io.StringIO()
gate = held["b"] = threading.Event()
with contextlib.redirect_stderr(said):
    end = time.monotonic() + LONG
    while (got := ask(made, row(1, "b", [5]))[0]) is LATE:
        assert time.monotonic() < end, "an entry whose filling never ends waits for good"
        time.sleep(0.01)
    gate.set()
    assert got is FAILED and until(made, row(2, "broken", [1]))[0] is FAILED
lines = said.getvalue().splitlines()
assert len(lines) == 2 and "0.3 s in all" in lines[0] and "ValueError" in lines[1] and "client" not in lines[1], lines
assert right(row(1, "c", [5]), until(made, row(1, "c", [5]))[0]) and right(row(2, "a", [5]), until(made, row(2, "a", [5]))[0]), "after a failure nothing goes on"

made = pool(seconds=0.3)
held["b"] = threading.Event()
assert ask(made, row(1, "b", [5]))[0] is LATE
filling.GAP = 0.05
time.sleep(0.5)
assert ask(made, row(1, "b", [5]))[0] is LATE, "the time in which nobody asked counts"
held["b"].set()
print("ok   a filling that takes long holds up nobody else, and every mask is the right one")
