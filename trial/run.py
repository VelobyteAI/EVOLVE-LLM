"""Plays a load against a worker with a made-up model of 16 sequences and says which reply stood still or lost its sequence, and why."""
import bisect, collections, http.client, json, os, random, shutil, signal, statistics, subprocess, sys, tempfile, threading, time
from pathlib import Path
image, load, clients, secs = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
kind = {"silent": "fresh", "stops": "fresh", "leave": "mix", "fails": "mix"}.get(load, load); PORT = 18377; CHATS = 0 if load != "chats" else int(os.environ.get("CHATS", 40)); PAUSE = float(os.environ.get("PAUSE", 0)); HEAD = 3 if load in ("chats", "twice") else 7
here = Path(__file__).resolve().parent; root = here.parent
f = Path(tempfile.mkdtemp()) / "image"; shutil.copytree(image, f); (f / "offline.verdict").chmod(0o755); log = f / "calls"
# the limits the image was built with, or is to be started with, and the server of the tree it comes from
limits = json.loads(((f / "limits.json") if (f / "limits.json").exists() else here / "config.json").read_text()); limits.pop("callable", None)
(f / "conf.json").write_text(json.dumps({**limits, "port": PORT}))
served = Path((f / "tree").read_text().strip()) if (f / "tree").exists() else root
(f / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps({"command": ["python3", str(here / "child.py"), str(log), "0.003", "fails" if load == "fails" else kind]}), "trusted"]))
if load in ("chats", "twice"):
    # a next turn holds the whole last reply only if the prompt doesn't end with a think block
    if (f / "profile.json").exists():
        profile = json.loads((f / "profile.json").read_text()); profile["template"]["close"] = profile["template"]["close"][:3]; (f / "profile.json").write_text(json.dumps(profile))
    else:
        run = {**json.loads((here / "config.json").read_text()), **limits}; bare = served / "models" / "bare.json"
        profile = json.loads((served / "models" / f"{run['model']}.json").read_text()); profile["template"]["close"] = profile["template"]["close"][:3]; bare.write_text(json.dumps(profile))
        (f.parent / "bare-config.json").write_text(json.dumps({**run, "model": "bare"})); (f.parent / "facts").mkdir()
        subprocess.run([os.environ["ASSET_PYTHON"], "-I", "-S", served / "framework/tools/profile.py", f.parent / "bare-config.json", f.parent / "facts"], check=True)
        bare.unlink()
        shutil.copy(f.parent / "facts/model.bin", f / "model.bin")
env = {**os.environ, "ENDS": "1", **({"PLAIN": "1"} if load == "silent" else {}), **({"ENDS_AT": "9,30"} if load == "stops" else {})}
p = subprocess.Popen([served / "serve", f, f / "conf.json"], stdout=subprocess.PIPE, stderr=open(f / "err", "w"), text=True, env=env)
if "ready" not in p.stdout.readline(): print(load, "did not start:", (f / "err").read_text()[-600:]); sys.exit(1)
begin = time.time(); end = begin + secs; came, done, first, bad = collections.defaultdict(list), {}, {}, []
def words(r, n): return "".join(f" w{r.randrange(9999)}" for _ in range(n))
told, left = {}, {}
FREE = os.environ.get("LENGTHS")
def ask(name, messages, most, tag=None, leave=None):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=300); came[name].append(time.time()); key = (name, len(came[name])); said = told[key] = []; text = ""
    c.request("POST", "/v1/chat/completions", json.dumps({"messages": messages, **({} if FREE else {"max_tokens": most}), "stream": True, **({"tag": tag} if tag else {})}))
    if leave and leave[0] == "waiting":
        # gone before the first token
        time.sleep(leave[1]); left[key] = time.time(); c.sock.close(); c.close(); return text
    a = c.getresponse()
    if a.status != 200: bad.append((a.status, a.read()[:200]))
    for l in a:
        if l.startswith(b"data: {"):
            piece = json.loads(l[6:])
            if "choices" not in piece: bad.append((1, "word that it failed")); break
            new = piece["choices"][0]["delta"].get("content")
            if new: text += new; said.append(time.time()); first.setdefault(key, time.time())
            if leave and len(said) >= leave[1]:
                # gone in the middle of the reply
                left[key] = time.time(); a.close(); c.close(); return text
    done[key] = time.time(); return text
long_ones = set()
def client(i):
    try: plays(i)
    except (OSError, http.client.HTTPException) as e: bad.append((0, type(e).__name__))
def plays(i):
    r = random.Random(i); n = 0; time.sleep(0.01 * i)
    while time.time() < end:
        n += 1; name = f"{i} {n}"
        if i < CHATS:
            said = []
            for turn in range(4):
                said.append({"role": "user", "content": (name if turn == 0 else "") + words(r, 6)}); said.append({"role": "assistant", "content": ask(name, said, 340)}); time.sleep(PAUSE)
                if sum(len(x["content"]) for x in said) > 1500: break
            continue
        if load == "same":
            # three clients ask the same question, one shortly after the other
            r = random.Random(i // 3 * 1000 + n); name = f"{i // 3} {n}"; time.sleep(0.02 * (i % 3))
            ask(name, [{"role": "user", "content": name + words(r, r.choice([8, 12, 20]))}], 340); continue
        if load == "twice" and i < 24:
            # an older question that goes on from the whole reply, and then the reply's own question once more
            q = {"role": "user", "content": name + words(r, 8)}; text = ask(name, [q], 340)
            older = threading.Thread(target=ask, args=(name, [q, {"role": "assistant", "content": text}, {"role": "user", "content": words(r, 6)}], 340))
            older.start(); time.sleep(0.005); ask(name, [q], 340); older.join(); continue
        if load == "full": ask(name, [{"role": "user", "content": name + words(r, 12)}], 340, "x" * r.randrange(*map(int, os.environ.get("TAG", "50000,64000").split(",")))); continue
        if load == "even": size, most = r.choice([8, 12, 20]), 900
        elif load == "guessers": size, most = (r.randrange(265, 330) if i % 3 == 0 else r.choice([8, 12, 20])), 340
        elif load == "long": size, most = r.randrange(160, 250), 340
        elif load == "beside": size, most = (r.randrange(265, 330) if i % 3 == 0 else r.choice([8, 12, 20])), 340
        elif load == "writers": size, most = (r.randrange(265, 330) if i >= 12 else 8), 340
        else: size, most = (120 if kind == "edit" or (kind == "mix" and r.random() < .3) else r.choice([8, 12, 20, 40])), 900
        if size > 100: long_ones.add(name)
        going = None
        if load == "leave" and r.random() < (.6 if i < 16 else .25): going = ("waiting", r.random() * .3) if r.random() < .3 else ("writing", r.randrange(1, 300))
        ask(name, [{"role": "user", "content": name + words(r, size)}], most, leave=going)
T = [threading.Thread(target=client, args=(i,)) for i in range(clients)]
[t.start() for t in T]; [t.join() for t in T]; early = p.poll(); p.send_signal(signal.SIGINT); p.wait(30)
print(f"    the worker {'lived through the play' if early is None else f'ENDED BY ITSELF with exit {early}'}, over {time.time() - begin:.0f} s; largest call {max([int(x) for x in open(str(log) + ".sizes")] or [0])} words")
S, SRC, KEEP, FED, WANT, NAME, REPLY, LEN, HEADS, RIGHT, STOP, NAMED, FAILED = range(13)
calls = [json.loads(l) for l in open(log)]; where = collections.defaultdict(list); inside = [c for c in calls if c[1] < end]
def whose(e, at):
    # which turn of a chat; a reply's last entry can still be read after the next turn was asked
    if e[NAME] not in came: return None
    turn = max(1, bisect.bisect(came[e[NAME]], at))
    return (e[NAME], turn - 1 if turn > 1 and e[HEADS] == turn - 1 and e[FED] <= 5 else turn)
for n, at, rec in calls:
    for e in rec:
        if whose(e, at): where[whose(e, at)].append((n, at, e))
writes = lambda k, e: e[HEADS] == k[1] and e[REPLY] >= HEAD
rows, lost, moved = [], [], 0; idle = 0
for k, v in where.items():
    for (n, at, a), (m, bt, b) in zip(v, v[1:]):
        idle += max(0, min(m, len(inside)) - n - 2)
        if writes(k, a): rows.append((m - n, k, n, a, m, b))
        moved += a[S] != b[S]
        # what is known to be right once the entry's guess is checked
        sure = a[LEN] - (max(a[WANT], 1) - 1); again = sure - b[KEEP]
        if again > 8: lost.append((again, k, n, a, m, b))
seen = [c[1] for c in calls]; pauses = sorted(((bisect.bisect(seen, b) - bisect.bisect(seen, a), k, a, b) for k, v in told.items() for a, b in zip(v, v[1:])), key=lambda x: -x[0])
rows.sort(key=lambda r: -r[0]); stood = [r for r in rows if r[0] > 20]
tokens = sum(max([e[REPLY] for _, at, e in v if at < end and writes(k, e)] or [HEAD]) - HEAD for k, v in where.items())
def what(k, n):
    before = [e for x, _, e in where[k] if x < n]
    return "new" if not before else "running" if writes(k, before[-1]) else "half-read"
def taker(n, a, m, k):
    return next(((c, whose(e, at), e) for c, at, rec in calls[n + 1:m + 1] for e in rec if e[S] == a[S] and whose(e, at) not in (None, k)), None)
def ghost(c):
    # a reply that has ended by a stop, with an entry still in the other call
    return any(any(x < c - 1 and o[STOP] and writes(whose(e, calls[c - 1][1]), o) for x, _, o in where.get(whose(e, calls[c - 1][1]), [])) for e in calls[c - 1][2])
kinds = collections.Counter()
for again, k, n, a, m, b in lost:
    t = taker(n, a, m, k); state = "writing" if writes(k, a) else "half-read"
    kinds[(state, "to nobody seen" if not t else "to a " + what(t[1], t[0]) + " one", "finished one still in the other call" if t and ghost(t[0]) else "none finished in the other call")] += 1
times = [c[1] for c in calls]
def wait(want):
    # from the question to its first token, in seconds and in calls
    s, n = [], []
    for k in first:
        asked_at = came[k[0]][k[1] - 1]
        if (k[0] in long_ones) == want and asked_at < end: s.append(first[k] - asked_at); n.append(bisect.bisect(times, first[k]) - bisect.bisect(times, asked_at))
    return sorted(s), sorted(n)
def ways(x):
    at = lambda v, p: v[min(len(v) - 1, int(p * len(v)))]
    return "s " + "/".join(f"{at(x[0], p):.2f}" for p in (.5, .95, 1)) + " calls " + "/".join(str(at(x[1], p)) for p in (.5, .95, 1)) if x[0] else "-"
whole = [(v[-1][0] - v[0][0] + 1, v[-1][2][REPLY] - HEAD) for k, v in where.items() if k in done and done[k] < end and v[-1][2][REPLY] > HEAD]
quarters = lambda x: [x[0][min(len(x[0]) - 1, int(p * len(x[0])))] for p in (.5, .95, 1)] if x[0] else None
if os.environ.get("VERDICT"):
    # in the loads where the same text is asked more than once, the log can't tell who read what
    twice = 0 if load in ("same", "twice") else sum(x[0] for x in lost if x[4] < len(inside))
    Path(os.environ["VERDICT"]).write_text(json.dumps({"ended": early, "over": sum(x[0] > 20 for x in pauses), "tokens": tokens, "done": sum(t < end for t in done.values()), "entries": sum(len(c[2]) for c in inside) / max(1, len(inside)), "failed": len(bad), "away": sum(a[S] != b[S] for v in where.values() for (_, _, a), (_, _, b) in zip(v, v[1:]) if a[FAILED]), "short": quarters(wait(False)), "long": quarters(wait(True)), "pause": pauses[0][0] if pauses else 0, "per100": 100 * sum(x[0] for x in whole) / max(1, sum(x[1] for x in whole)), "sent": sum(e[WANT] > 1 for c in inside for e in c[2]), "through": sum(e[RIGHT] for c in inside for e in c[2] if e[WANT] > 1), "right": sum(e[RIGHT] for c in inside for e in c[2] if e[WANT] > 1) / max(1, tokens), "again": round(100 * twice / max(1, sum(e[FED] for c in inside for e in c[2])))}))
print(f"{load} {clients}: replies {len(done)} refused {len(bad)} | in {secs:.0f} s: calls {len(inside)} entries/call {sum(len(c[2]) for c in inside) / len(inside):.2f} reply tokens {tokens} fed {sum(e[FED] for c in inside for e in c[2])} begun but resting/call {idle / len(inside):.2f} | writing: longest run {rows[0][0]}, over 2: {sum(r[0] > 2 for r in rows)} of {len(rows)}, over 20: {len(stood)} | calls with a finished one in the other {sum(ghost(c) for c in range(2, len(inside))) / len(inside):.0%} | lost {len(lost)} writing {sum(writes(x[1], x[3]) for x in lost)} tokens again {sum(x[0] for x in lost)} moved {moved} | first token median/95%/longest: short {ways(wait(False))} long {ways(wait(True))}")
if load == "twice": print(f"    replies written while an older question that begins with them waited: {sum((n, 3) in first and (n, 2) in first and came[n][1] < came[n][2] < done[(n, 3)] < first[(n, 2)] for n in came)}")
if load == "same": print(f"    questions asked again while a copy was writing: {sum(first.get((n, j), 9e18) < came[n][j] < done[(n, j)] for n in came for j in range(1, len(came[n])))}")
if load == "fails":
    broke = [(k, a, b) for k, v in where.items() for (_, _, a), (_, _, b) in zip(v, v[1:]) if a[FAILED]]
    print(f"    failed entries {sum(e[FAILED] for c in calls for e in c[2])}, of questions that went on {len(broke)}, in another sequence {sum(a[S] != b[S] for _, a, b in broke)}; answered with word that it failed {len(bad)}")
if left:
    after = [sum(at > gone + .02 for _, at, _ in where.get(k, [])) for k, gone in left.items()]
    print(f"    clients that left {len(left)}, before their first token {sum(k not in first for k in left)}; entries for them more than 20 ms later: {sum(after)}, most for one {max(after)}")
print(f"    calls for each 100 tokens of a reply {100 * sum(x[0] for x in whole) / max(1, sum(x[1] for x in whole)):.2f} in {len(whole)} whole replies")
sent = [e for c in inside for e in c[2] if e[WANT] > 1]
between = sum(1 for v in where.values() for (_, _, a), (_, _, b), (_, _, c) in zip(v, v[1:], v[2:]) if a[WANT] > 1 and b[NAMED] and c[WANT] > 1)
print(f"    replies done in the time {sum(t < end for t in done.values())}, pieces of text told {sum(t < end for v in told.values() for t in v)}, guesses sent {len(sent)}, tokens guessed {sum(e[WANT] - 1 for e in sent)}, right {sum(e[RIGHT] for e in sent)}, went ahead without a guess between two guesses {between}")
print(f"    at the client: longest pause in calls {[x[0] for x in pauses[:5]]}, over 20: {sum(x[0] > 20 for x in pauses)}, over 4: {sum(x[0] > 4 for x in pauses)} of {len(pauses)}")
if load in ("same", "twice", "full"):
    for d, k, a, b in pauses[:int(os.environ.get("SHOW", 4))]:
        lo, hi = bisect.bisect(seen, a), bisect.bisect(seen, b)
        print(f"    ^ {k}: {d} calls, {lo}..{hi}: " + " | ".join(f"{x - lo}: " + " ".join(f"s{e[S]}<{e[SRC]} {e[KEEP]}+{e[FED]}w{e[WANT]}" for e in calls[x][2] if e[NAME] == k[0]) for x in range(max(0, lo - 3), min(len(calls), hi + 1)) if any(e[NAME] == k[0] for e in calls[x][2]))[:700])
if load in ("same", "twice"): kinds.clear(); lost.clear(); rows.clear()
for r, x in kinds.most_common(): print(f"    {x} x {', '.join(r)}")
if os.environ.get("TRACE"):
    # what happens to prompts between two pieces, in words
    share = lambda x, of: "none" if not x else "all" if x == of else "nearly all" if x > .9 * of else "most" if x > .5 * of else "some"
    half = [(k, n, a, m, b, taker(n, a, m, k)) for again, k, n, a, m, b in lost if not writes(k, a) and m < len(inside)]
    print(f"WORDS {load}: prompts that lost their sequence half-read: {'none' if not half else 'some' if len({x[0] for x in half}) < 10 else 'many'}")
    if half:
        by = [x for x in half if x[5]]; size = len(by); times = collections.Counter(x[0] for x in half)
        asked_first = lambda x: came[x[5][1][0]][x[5][1][1] - 1] < came[x[0][0]][x[0][1] - 1]
        print(f"WORDS   the sequence was taken in the very next call: {share(sum(x[5][0] == x[1] + 1 for x in by), size)}; within a few calls: {share(sum(x[5][0] <= x[1] + 4 for x in by), size)}")
        for who in ("new", "half-read", "running"): print(f"WORDS   by a question that was {who}: {share(sum(what(x[5][1], x[5][0]) == who for x in by), size)}")
        print(f"WORDS   by a question asked before it: {share(sum(asked_first(x) for x in by), size)}")
        print(f"WORDS   it was then read again from its opening: {share(sum(x[4][KEEP] < 16 for x in half), len(half))}; lost its sequence more than once: {share(sum(v > 1 for v in times.values()), len(times))} of these questions")
        k = times.most_common(1)[0][0]; tale = []
        for (n, _, a), (m, _, b) in list(zip(where[k], where[k][1:]))[:40]:
            hit = next((x for x in half if x[0] == k and x[1] == n), None)
            if hit: tale.append("a piece is read" + (", then a " + what(hit[5][1], hit[5][0]) + " question asked " + ("before" if asked_first(hit) else "after") + " it gets its sequence " + ("in the next call" if hit[5][0] == n + 1 else "a little later" if hit[5][0] <= n + 4 else "later") if hit[5] else ", then its text is gone") + (", and it starts again from the opening" if b[KEEP] < 16 else ", and it starts again part of the way"))
            elif not writes(k, a): tale.append("a piece is read and the next one follows")
            else: tale.append("the reply is being written"); break
        short = []
        for x in tale:
            if short and short[-1][0] == x: short[-1][1] += 1
            else: short.append([x, 1])
        short = [x + (" (this again and again)" if n > 2 else " (twice)" if n == 2 else "") for x, n in short]
        print("WORDS   the one that lost it most often: " + "; ".join(short[:9]))
for again, k, n, a, m, b in sorted(lost, key=lambda x: (not writes(x[1], x[3]), x[2] - x[4]))[:int(os.environ.get("SHOW", 4))]:
    t = taker(n, a, m, k)
    print(f"    - {k[0]}.{k[1]} {'writing' if writes(k, a) else 'half-read'}, last in call {n} seq {a[S]} keep {a[KEEP]} fed {a[FED]} want {a[WANT]} right {a[RIGHT]}; back in call {m} seq {b[S]} from {b[SRC]} keep {b[KEEP]} fed {b[FED]}, {again} again" + (f"; seq taken in call {t[0]} by {t[1][0]}.{t[1][1]} ({what(t[1], t[0])}, from {t[2][SRC]} keep {t[2][KEEP]} fed {t[2][FED]}, came {came[t[1][0]][t[1][1] - 1] - came[k[0]][k[1] - 1]:+.2f} s), finished one in the other call: {ghost(t[0])}; entries {[len(calls[x][2]) for x in range(max(0, n), min(len(calls), n + 5))]}" if t else ""))
for d, k, n, a, m, b in [r for r in rows if r[0] > 2][:int(os.environ.get("SHOW", 4))]:
    print(f"    ~ {k[0]}.{k[1]} writing, waited {d}: last in call {n} seq {a[S]} keep {a[KEEP]} fed {a[FED]} want {a[WANT]} right {a[RIGHT]}; back in call {m} seq {b[S]} from {b[SRC]} keep {b[KEEP]} fed {b[FED]}; calls between " + " | ".join(" ".join(f"{e[S]}:{e[FED]}" for e in calls[x][2]) for x in range(n + 1, min(m, n + 4))))
if load == "chats": print("    next turns that began on their chat's stored text:", sum(v[0][2][KEEP] > 60 for k, v in where.items() if k[1] > 1), "of", sum(k[1] > 1 for k in where))
if bad: print("   ", bad[:2])
if os.environ.get("LOG"): shutil.copy(log, os.environ["LOG"])
shutil.rmtree(f.parent)
