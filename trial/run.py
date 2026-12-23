"""Plays short and long questions against a worker with a made-up model and says which reply stood still, and why."""
import collections, http.client, json, os, random, shutil, signal, subprocess, sys, tempfile, threading, time
from pathlib import Path
image, load, clients, secs = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
kind, plain = ("fresh", True) if load == "silent" else (load, False)
here = Path(__file__).resolve().parent; root = here.parent; port = 18377
f = Path(tempfile.mkdtemp()) / "image"; shutil.copytree(image, f); (f / "offline.verdict").chmod(0o755); log = f / "calls"
(f / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps({"command": ["python3", str(here / "child.py"), str(log), "0.003", kind]}), "trusted"]))
(f / "conf.json").write_text(json.dumps({"port": port}))
env = {**os.environ, "ENDS": "1", **({"PLAIN": "1"} if plain else {})}
p = subprocess.Popen([root / "serve", f, f / "conf.json"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env); assert "ready" in p.stdout.readline()
end = time.time() + secs; came, done, gaps, bad = {}, {}, {}, []
def client(i):
    r = random.Random(i); n = 0; time.sleep(0.01 * i)
    while time.time() < end:
        n += 1; name = f"{i} {n}"; long = kind == "edit" or (kind == "mix" and r.random() < .3)
        text = name + "".join(f" w{r.randrange(9999)}" for _ in range(120 if long else r.choice([8, 12, 20, 40])))
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=300); came[name] = time.time(); last = None; big = 0
        c.request("POST", "/v1/chat/completions", json.dumps({"messages": [{"role": "user", "content": text}], "max_tokens": 900, "stream": True})); a = c.getresponse()
        if a.status != 200: bad.append(a.status)
        for l in a:
            if l.startswith(b"data: {") and json.loads(l[6:])["choices"][0]["delta"].get("content"):
                now = time.time(); big = max(big, now - last) if last else 0; last = now
        done[name] = time.time(); gaps[name] = big
T = [threading.Thread(target=client, args=(i,)) for i in range(clients)]
[t.start() for t in T]; [t.join() for t in T]; p.send_signal(signal.SIGINT); p.wait(30)
calls = [json.loads(l) for l in open(log)]; where = collections.defaultdict(list)
for n, at, rec in calls:
    for e in rec: where[e[5]].append((n, at, e))
rows = []
for q, v in where.items():
    for a, b in zip(v, v[1:]):
        if a[2][6] and a[2][6] > 3: rows.append((b[0] - a[0], q, a, b))
rows.sort(key=lambda r: -r[0]); stood = [r for r in rows if r[0] > 20]
print(f"{load}, {clients} open for 16 sequences: replies {len(done)}, refused {len(bad)}, calls {len(calls)}, calls with a guess {sum(any(e[4] > 1 for e in c[2]) for c in calls)}, longest pause {max(gaps.values()):.2f} s, longest runs of calls {[r[0] for r in rows[:6]]}, stood over 20 calls: {len(stood)}")
tally = collections.Counter()
for d, q, (n, at, a), (m, bt, b) in stood:
    took = next(((c, e) for c, _, rec in calls[n + 1:m + 1] for e in rec if e[0] == a[0] and e[5] != q), None)
    free = older = None
    if took:
        c = took[0]; busy = set(); hold = {}
        for x, _, rec in calls[:c]:
            for e in rec: hold[e[0]] = e[5]
        free = [s for s in range(16) if s != a[0] and (s not in hold or where[hold[s]][-1][0] < c - 1)]
    left = max(a[7] - a[4] + 1, b[7]) - b[2]; first = lambda k: where[k][0]
    begun = [k for k in where if k and k != q and n < first(k)[0] < m]
    size = lambda k: next((x[2][7] - x[2][6] for x in where[k] if x[2][6]), 0)
    older = [k for k in came if came[k] < came.get(q, 0) and done.get(k, 0) > bt]
    r = (a[4] > 1, took is not None, bool(free), left > 8, not older); tally[r] += 1
    if stood.index((d, q, (n, at, a), (m, bt, b))) < 3:
        need = left
        print(f"  question {q}: stood {d} calls after {a[6]} tokens; last entry: sequence {a[0]}, wanted {a[4]}, of which right {min(b[7] - a[7] + a[4] - 1, a[4] - 1) if b[7] > a[7] - a[4] else 'not seen'}")
        if took: print(f"    its sequence went to question {took[1][5]} (fed {took[1][3]}, came {came.get(took[1][5], 0) - came[q]:+.2f} s after it) {took[0] - n} calls later; free besides: {len(free)}; entries in that call {len(calls[took[0]][2])}")
        print(f"    went on in sequence {b[0]}, kept {b[2]}, computed {left} again; begun meanwhile {len(begun)}, with fewer tokens than it {sum(size(k) < need for k in begun)}; older ones still open {len(older)}")
for r, k in tally.most_common(): print(f"  {k} x: " + ", ".join(w for w, x in zip(["last entry a guess" if r[0] else "last entry no guess", "lost its sequence" if r[1] else "kept its sequence", "another was free" if r[2] else "no other was free", "computed again" if r[3] else "nothing to compute again", "went on as the oldest" if r[4] else "older ones open"], r)))
shutil.rmtree(f.parent)
