"""play.py DIR check: plays made-up texts and compares today's guesser with a second writing of it, in words.
play.py DIR texts FILE.json... > TABLE: plays every part over each file, a list of [prompt, reply], and gives one line for each part and file."""
import threading, json, random, struct, subprocess, sys, time
from pathlib import Path
here = Path(sys.argv[1]); LOG = {}; FIELDS = "calls asked silent sent guessed right tokens".split()
parts = [l.rstrip("\n").split("\t") for l in open(here / "parts.txt")]
def packed(talks): return b"".join(struct.pack(f"<{2 + len(p) + len(r)}I", len(p), len(r), *p, *r) for p, r in talks)
def run(which, body, plays=1, seats=16, count=16, limit=600):
    begin = time.perf_counter()
    done = subprocess.run([here / "guess_play"], input=struct.pack("<4I", which, plays, seats, count) + body, capture_output=True, timeout=limit)
    took = time.perf_counter() - begin
    if done.returncode or len(done.stdout) < 32: raise RuntimeError(f"exit {done.returncode}")
    said = struct.unpack(f"<{len(done.stdout) // 4}I", done.stdout); talks = 0; at = 0
    while at < len(body): a, b = struct.unpack_from('<2I', body, at); at += 4 * (2 + a + b); talks += 1
    rounds = said[8:8 + talks]; log = list(zip(*[iter(said[8 + talks:8 + talks + said[7]])] * 3)); trace = said[8 + talks + said[7]:]
    got = dict(zip(FIELDS, said)); assert sum(c[2] for c in log) == got["guessed"] and sum(c[1] for c in log) == got["sent"]
    LOG[which, threading.get_ident()] = log, rounds, trace; return got, took
def found(x, least, longest, stretch, window, most):
    last = len(x) - 1; best = 0; at = last; end = last; left = min(window, last)
    while left > 0 and best < longest:
        after = end; end -= 1; left -= 1; same = 0
        while same < longest and same <= end and x[end - same] == x[last - same]: same += 1
        if same > best: best, at = same, after
    return x[at:at + min(best * stretch, most)] if best >= least else []
def evened(total, least, guesses):
    if sum(map(len, guesses)) <= total: return guesses
    left, go = total, []
    for g in guesses:
        z = min(len(g), least); go.append(len(g) if z <= left else 0); left -= z if z <= left else 0
    most = least
    while most < total and sum(min(a, most + 1) for a in go) <= total: most += 1
    return [g[:min(a, most)] for g, a in zip(guesses, go)]
def mirror(talks, seats=16, count=16):
    """Today's guesser written a second time: evenly_cut 112 3 (second_chance 100 16 64 2 (self_suffix 4 8 2 4096))."""
    t = dict.fromkeys(FIELDS, 0); quiet = 0
    line = [dict(text=list(p), reply=r, got=0, begun=False, tried=0, right=0) for p, r in talks]
    while line:
        every = quiet >= 64; quiet = 0 if quiet >= 65 else quiet + 1; says = []; caps = []
        for q in line:
            cap = min(count, len(q["reply"]) - q["got"] - 1) if q["begun"] else 0; caps.append(cap)
            g = found(q["text"], 4, 8, 2, 4096, cap) if cap else []
            says.append(g if every or q["tried"] < 16 or 100 * q["tried"] < 100 * len(g) * q["right"] else [])
        says = evened(112, 3, says); t["calls"] += 1; free = seats - sum(q["begun"] for q in line)
        for q, g, cap in zip(line, says, caps):
            if not q["begun"]:
                if not free: continue
                free -= 1; q["begun"] = True; j = 0
            else:
                rest = q["reply"][q["got"]:]; j = 0
                while j < len(g) and g[j] == rest[j]: j += 1
                t["asked"] += cap > 0; t["silent"] += cap > 0 and not g; t["sent"] += bool(g); t["guessed"] += len(g); t["right"] += j; q["tried"] += len(g); q["right"] += j
            q["text"] += q["reply"][q["got"]:q["got"] + j + 1]; q["got"] += j + 1; t["tokens"] += j + 1
        line = [q for q in line if q["got"] < len(q["reply"])]
    return t
def made_up(kind, seed):
    r = random.Random(seed); talks = []
    for i in range(40):
        prompt = [r.randrange(3000) for _ in range(r.choice([12, 40, 160]))]; text = list(prompt); reply = []
        while len(reply) < r.randrange(30, 260):
            if kind == "copies" and r.random() < .4: a = r.randrange(len(text)); new = text[a:a + r.randrange(3, 40)]
            elif kind == "circles" and len(text) > 9 and r.random() < .9: new = [text[-9]]
            else: new = [r.randrange(3000)]
            reply += new; text += new
        talks.append([prompt, reply])
    return talks
if sys.argv[2] == "check":
    wrong = 0
    for kind in ("copies", "circles", "fresh"):
        talks = made_up(kind, 7); got, _ = run(0, packed(talks)); want = mirror(talks); wrong += got != want
        print(f"today's guesser on {kind}: " + ("the same as its second writing, to the token" if got == want else f"NOT the same: {got} {want}"))
    body = packed(made_up("copies", 8)); all_tokens = sum(len(r) for _, r in made_up("copies", 8))
    for which, name, form, row, _ in parts:
        try:
            got, _ = run(int(which), body, limit=120)
            if got["tokens"] != all_tokens: print("WRONG COUNT", name, form, row); wrong += 1
        except (RuntimeError, subprocess.TimeoutExpired) as e: print("NOT PLAYED", name, form, row, type(e).__name__, e if isinstance(e, RuntimeError) else ""); wrong += 1
    print("every part was played to the end" if not wrong else f"{wrong} things to look at"); sys.exit(wrong > 0)
print("file\tpart\tform\tvalues\t" + "\t".join(FIELDS) + "\tus_an_ask\tus_a_call")
for file in sys.argv[3:]:
    body = packed(json.loads(Path(file).read_text()))
    def timed(which, count):
        got, one = run(which, body, 1, count=count); plays = max(2, min(40, int(.3 / max(one, .002)))); _, more = run(which, body, 1 + plays, count=count); return got, (more - one) / plays
    quiet, bare = timed(next(int(p[0]) for p in parts if p[1] == "self_suffix"), 0); a_call = bare / quiet["calls"]
    for which, name, form, row, _ in parts:
        try: got, took = timed(int(which), 16)
        except (RuntimeError, subprocess.TimeoutExpired) as e: print(f"{Path(file).stem}\t{name}\t{form}\t{row}\tNOT PLAYED {e}", flush=True); continue
        own = max(0, took - a_call * got["calls"])
        print("\t".join([Path(file).stem, name, form, row, *(str(got[f]) for f in FIELDS), f"{1e6 * own / max(1, got['asked']):.2f}", f"{1e6 * own / got['calls']:.1f}"]), flush=True)
