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
def up(a, b): return -(-a // b)
r = random.Random(5); worse = 0
for seats, long, b, kind in itertools.product((4, 16, 32, 64), (60, 700, 3300), (0, 1), (11, 12)):
    budget = 2048 if b else 512; ts = []
    for i in range(seats + seats // 2):
        p = [r.randrange(3000) for _ in range(long)]; q = [r.randrange(3000) for _ in range(700)]; ts.append((p, q, 0, 0))
    c, w, rows = run(b, seats, 60 + 2 * seats, kind, 0, ts); after = max(x[2] for x in rows)
    rough = seats + 1; fine = 1 + up(seats, max(1, up(budget - 256 - seats, long + 700)))
    print(f"sequences {seats} text {long} to {long + 700} budget {budget} {'fails' if kind == 11 else 'refused'} once: silent after own failure {after}, before it {max(x[1] for x in rows)}; bound by sequences {rough}, with the lengths {fine}; calls {c}, whole {all(x[0] == 700 for x in rows)}", file=out, flush=True)
    worse += after > rough; wrong += after > fine
print("by sequences alone: " + ("held every time" if not worse else "NOT held")); print("with the lengths: " + ("held every time" if not wrong else "NOT held"))
sys.exit(worse > 0)
