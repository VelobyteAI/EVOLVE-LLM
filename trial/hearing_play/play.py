"""The engine that hears guesses, over a made-up callable that reports them right, wrong, late, for another entry, broken or all of it by turns. Words to the log, numbers to the artifact."""
import random, struct, subprocess, sys
from pathlib import Path
here = Path(sys.argv[1]); out = open(here / "heard.txt", "w"); bad = 0
MODES = ["nothing reported", "right", "wrong", "late by one", "named for another entry", "longer than the report", "behind a kind nobody knows", "all of these by turns"]
def talks(seed, count, longest, spread):
    r = random.Random(seed); made = []
    for i in range(count):
        p = [i] + [r.randrange(3000) for _ in range(r.randrange(8, longest))]; q = [r.randrange(3000) for _ in range(r.randrange(20, 300))]
        if i % 2: q = (q[:10] * 30)[:len(q)]
        made.append((p, q, r.randrange(spread + 1), r.choice([0, 40])))
    return made
def run(kind, seats, mode, ts):
    body = struct.pack("<4I", kind, seats, mode, 0) + b"".join(struct.pack(f"<{3 + len(p) + len(q)}I", len(p), len(q), c + 65536 * m, *p, *q) for p, q, c, m in ts)
    done = subprocess.run([here / "hearing_play"], input=body, capture_output=True, timeout=300)
    if done.returncode: raise RuntimeError(f"exit {done.returncode}")
    return struct.unpack("<5I", done.stdout)
for kind, name in enumerate(["learned alone", "text guesses behind"]):
    base = None
    for mode, word in enumerate(MODES):
        whole = count = calls = guessed = right = 0
        for seed, (seats, longest, spread) in enumerate([(4, 40, 0), (8, 900, 30), (16, 60, 0), (32, 1500, 60)]):
            w, n, c, g, r = run(kind, seats, mode, talks(seed, 3 * seats, longest, spread)); whole += w; count += n; calls += c; guessed += g; right += r
        base = base or calls; print(name, "|", word, "| replies whole", whole, "of", count, "| calls", calls, "| guessed", guessed, "right", right, file=out, flush=True)
        fewer = calls < .5 * base; fine = whole == count and (guessed > 0 if (kind, mode) == (1, 0) else True) and (guessed == 0 if (kind, mode) == (0, 0) else True) and (fewer if mode == 1 else True) and not (mode in (2, 3, 4, 5, 6) and kind == 0 and right > .01 * max(1, guessed) + 5)
        print(f"{name}, {word}: " + ("every reply is the model's own" if whole == count else "A REPLY IS WRONG OR LACKS SOMETHING") + (", in less than half the calls" if fewer else "") + ("" if fine else ", NOT as expected"), flush=True); bad += not fine
print("all as expected" if not bad else "something isn't as expected"); sys.exit(bad > 0)
