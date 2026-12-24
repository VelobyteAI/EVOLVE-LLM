"""play.py DIR check: made-up texts, two calls out, every part played to its end, in words."""
import random, struct, subprocess, sys
from pathlib import Path
here = Path(sys.argv[1]); parts = [l.rstrip("\n").split("\t") for l in open(here / "parts.txt")]; FIELDS = "calls asked silent sent guessed right wall".split()
def packed(talks):  # prompt, reply, need, arrival in us, copy
    return b"".join(struct.pack(f"<{5 + len(p) + len(r)}I", len(p), len(r), need, at, copy, *p, *r) for p, r, need, at, copy in talks)
def run(which, body, talks, cost, plays=1, seats=16, count=16, gather=90, budget=512, lead=256, limit=900, cut=0, moving=0):
    done = subprocess.run([here / "guess_play"], input=struct.pack(f"<{9 + len(cost)}I", which, plays, seats, count, gather, budget, lead, *cost[:2], cut, moving, *cost[2:]) + body, capture_output=True, timeout=limit)
    if done.returncode or len(done.stdout) != 4 * (7 + 2 * talks): raise RuntimeError(f"exit {done.returncode}, {len(done.stdout)} bytes")
    said = struct.unpack(f"<{7 + 2 * talks}I", done.stdout); return dict(zip(FIELDS, said)), said[7:7 + talks], said[7 + talks:]
if __name__ == "__main__":
    r = random.Random(3); talks = []
    for i in range(40):
        p = [r.randrange(3000) for _ in range(r.choice([20, 60, 400]))]; t = list(p)
        while len(t) - len(p) < 150: a = r.randrange(len(t)); t += t[a:a + 20] if r.random() < .5 else [r.randrange(3000)]
        talks.append((p, t[len(p):], max(1, len(p) - 12 * (i % 3 == 0)), 1000 * i if i % 2 else 0, i % 3 == 0))
    talks.sort(key=lambda t: t[3]); cost = [170000, 18800, 12, 16, 64, 128, 192, 256, 320, 384, 448, 512, 640, 768, 1024] + ([3000000 + 400000 * k for k in range(12)] + [100, 100, 50000]) * 2; body = packed(talks); wrong = 0
    for which, name, _ in parts:
        try:
            got, _, ended = run(int(which), body, len(talks), cost); fair = all(ended) and got["wall"] == max(ended)
            print(name + ": " + ("played to the end" if fair else "NOT to the end")); wrong += not fair
        except (RuntimeError, subprocess.TimeoutExpired) as e: print("NOT PLAYED", name, e); wrong += 1
    sys.exit(wrong > 0)
