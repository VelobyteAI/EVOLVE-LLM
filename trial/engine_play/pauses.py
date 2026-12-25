"""How many landed calls can a reply that has begun go without a token? The engine itself, made-up texts. Words to the log, numbers to the artifact."""
import random, struct, subprocess, sys, itertools
from pathlib import Path
here = Path(sys.argv[1]); out = open(here / "pauses.txt", "w"); wrong = 0
def talks(seed, count, longest, spread, stop):
    r = random.Random(seed); made = []
    for i in range(count):
        size = r.choice([12, 60, 300, longest]) if longest > 300 else r.randrange(8, longest + 1); prompt = [i] + [r.randrange(3000) for _ in range(size)]; text = list(prompt); want = r.choice([5, 40, 200, 500])
        while len(text) - len(prompt) < want:
            if r.random() < .3: a = r.randrange(len(text)); text += text[a:a + r.randrange(4, 40)]
            else: text.append(r.randrange(3000))
        reply = text[len(prompt):len(prompt) + want]; more = r.choice([0, 0, 50]) if stop else 0
        made.append((prompt, reply, r.randrange(spread + 1), more))
    return made
def run(budget, seats, every, kind, notes, ts):
    body = struct.pack("<5I", budget, seats, every, kind, notes) + b"".join(struct.pack(f"<{3 + len(p) + len(q)}I", len(p), len(q), c + 65536 * m, *p, *q) for p, q, c, m in ts)
    done = subprocess.run([here / "engine_play"], input=body, capture_output=True, timeout=600)
    if done.returncode: raise RuntimeError(f"exit {done.returncode}")
    said = struct.unpack(f"<{len(done.stdout) // 4}I", done.stdout); rows = list(zip(*[iter(said[2:])] * 3)); return said[0], said[1], rows
KINDS = {0: "one entry fails", 1: "a whole call fails", 2: "a whole call is refused"}
def look(name, holds, cases):
    global wrong
    worst = after = most = calls = plays = 0; unfinished = 0
    for budget, seats, every, kind, notes, ts in cases:
        c, w, rows = run(budget, seats, every, kind, notes, ts); plays += 1; calls += c; most = max(most, w); worst = max([worst] + [x[1] for x in rows]); after = max([after] + [x[2] for x in rows]); unfinished += 0 if every else sum(x[0] < len(t[1]) for x, t in zip(rows, ts) if False)
    print(name, "| plays", plays, "| calls", calls, "| most words in a call", most, "| silent landings, own entry well:", worst, "| after its own failure:", after, file=out, flush=True)
    fine = worst <= 1; print(f"{name}: " + ("never more than one silent call" if fine else "MORE than one silent call") + (", as expected" if fine == holds else ", NOT as expected"), flush=True); wrong += fine != holds
for budget, b in ((0, "budget as today"), (1, "budget four times that")):
    look(f"no failures, {b}", True, [(budget, s, 0, 0, 0, talks(k, 3 * s, l, a, True)) for k, (s, l, a) in enumerate(itertools.product((4, 16, 32), (60, 1500, 3400), (0, 200)))])
    for kind, word in KINDS.items():
        look(f"{word}, {b}", True, [(budget, s, e, kind, 0, talks(100 + k, 3 * s, l, a, True)) for k, (s, l, a, e) in enumerate(itertools.product((4, 16, 32), (60, 1500, 3400), (0, 200), (7, 30)))])
look("settings that just fit for everybody", True, [(b, 16, e, 1, 60000, talks(300 + e, 20, 60, 5, False)) for b in (0, 1) for e in (0, 23)])
look("settings too long for everybody at once (the control)", False, [(b, 20, 0, 0, 61680, talks(400, 24, 60, 5, False)) for b in (0, 1)])
print("all as expected" if not wrong else "something isn't as expected"); sys.exit(wrong > 0)
