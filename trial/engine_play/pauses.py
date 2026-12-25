"""One call is answered so that nobody can read it, and nothing goes wrong after it. How many calls land without a token for those who were in it, not counting that one? Words to the log, numbers to the artifact."""
import itertools, random, struct, subprocess, sys
from pathlib import Path
here = Path(sys.argv[1]); out = open(here / "pauses.txt", "w")
def run(budget, seats, call, ahead, ts):
    body = struct.pack("<5I", budget, seats, call, 12, ahead) + b"".join(struct.pack(f"<{3 + len(p) + len(q)}I", len(p), len(q), c, *p, *q) for p, q, c in ts)
    done = subprocess.run([here / "engine_play"], input=body, capture_output=True, timeout=600)
    if done.returncode: raise RuntimeError(f"exit {done.returncode}")
    said = struct.unpack(f"<{len(done.stdout) // 4}I", done.stdout); return said[0], list(zip(*[iter(said[2:])] * 6))
r = random.Random(7); top = {}; plays = seconds = nones = 0; over = []
for seats, begin, late, long, budget in itertools.product((2, 3, 4, 6, 8, 16), (0, 1), (0, 1, 2), (60, 700, 3300), (512, 2048)):
    first = seats - begin
    if first < 1: continue
    for call, ahead in itertools.product([40 + 2 * seats + long * seats // 256 + d for d in range(12)], (90, 0)):
        def talk(size, comes): return ([r.randrange(3000) for _ in range(max(1, size + r.randrange(-40, 40)))], [r.randrange(3000) for _ in range(700)], comes)
        ts = [talk(long, 0) for _ in range(first)]
        if late: ts += [talk(3300 if late == 2 else 60, call + 2 - d) for d in range(3)]
        calls, rows = run(budget, seats, call, ahead, ts); plays += 1
        hit = [x for x in rows if x[4] or x[3] or x[5]]
        most = max([x[3] for x in rows]); second = max(x[4] for x in rows); none = max(x[5] for x in rows)
        seconds += second > 0; nones += second > 0 and none > 0
        if any(x[0] < 699 for x in rows): print("not whole", seats, begin, late, long, budget, call, rows, file=out)
        key = (seats, budget, second > 0); top[key] = max(top.get(key, 0), most)
        if most >= seats: over.append((most - seats, seats, begin, late, long, budget, call, second, none))
        print(seats, begin, late, long, budget, call, ahead, "silent", most, "second", second, "none of them", none, file=out, flush=True)
for key in sorted(top): print("sequences %d budget %d second call out %s: most silent %d" % (*key, top[key]), file=out)
for line in sorted(over, reverse=True)[:60]: print("at least as many as sequences: by %d, sequences %d, one place open %d, late %d, text %d, budget %d, call %d, second %d, none of them %d" % line, file=out)
print("plays", plays, "with a second call out", seconds, "where none could start at that landing", nones, file=out)
print("never more than sequences" if not over or max(over)[0] <= 0 else "more than sequences at least once")
print("never more than one above" if not over or max(over)[0] <= 1 else "more than one above at least once")
print("a second call was out in some plays" if seconds else "a second call was never out"); print("none could start at that landing in some plays, a second call out" if nones else "a new call always started at that landing")
