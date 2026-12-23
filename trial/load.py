import http.client, json, struct, subprocess, sys, signal, time, threading
from pathlib import Path
image, config, work = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
NAMES = ("steps", "entries", "tokens", "drawn", "answers", "borrowed", "failures", "nanoseconds")
port = json.loads(Path(config).read_text())["port"]; model = json.loads(Path("models/qwen3.json").read_text())["model"]
asks = [json.loads(l) for l in Path(work).read_text().splitlines()]
server = subprocess.Popen(["./serve", str(image), config], stdout=subprocess.PIPE, text=True)
if "ready" not in server.stdout.readline(): raise SystemExit("the worker did not start")
steps = lambda: struct.unpack("=8Q", (image / "report").read_bytes())[0]
began = time.monotonic(); rows = [None] * len(asks)
def ask(i, r):
    time.sleep(max(0, began + r["at"] - time.monotonic())); sent = steps(); first = None; status = prompt = None; done = False
    link = http.client.HTTPConnection("127.0.0.1", port, timeout=200)
    link.request("POST", "/v1/chat/completions", json.dumps({"model": model, "messages": [{"role": "user", "content": r["content"]}], "max_tokens": r["max_tokens"], "stream": True}))
    reply = link.getresponse(); status = reply.status
    for l in reply:
        if l.startswith(b"data: {"):
            d = json.loads(l[6:]); done = done or bool(d.get("choices") and d["choices"][0].get("finish_reason")); prompt = (d.get("usage") or {}).get("prompt_tokens", prompt)
            if first is None and d.get("choices") and d["choices"][0]["delta"].get("content"): first = steps()
    rows[i] = (status, done, prompt, sent, first, steps())
threads = [threading.Thread(target=ask, args=x) for x in enumerate(asks)]
[t.start() for t in threads]; [t.join() for t in threads]
totals = dict(zip(NAMES, struct.unpack("=8Q", (image / "report").read_bytes())))
server.send_signal(signal.SIGTERM); server.wait()
print("RESULT whole", sum(r[0] == 200 and r[1] for r in rows), "of", len(rows), "exit", server.returncode, totals)
long = [r for r in rows if r[2] and r[2] > 1000]; short = [r for r in rows if r[2] and r[2] <= 1000]
wait = sorted((r[4] or r[5]) - r[3] for r in short); print("RESULT short: prompt tokens", min(r[2] for r in short), max(r[2] for r in short), "calls to first text: median", wait[len(wait) // 2], "most", wait[-1])
print("RESULT most open at once", max(sum(r[3] <= n < r[5] for r in rows) for n in range(0, totals["steps"], 5)))
by = {}
for l in (image / "trace").read_text().splitlines():
    call, name, seat, source, keep, count, want = l.split(); by.setdefault(name, []).append((int(call), int(seat), int(source), int(keep), int(count), int(want)))
named = {}
for name, es in by.items():
    size = max(k + c for _, _, _, k, c, _ in es)
    if size > 1000: named[name] = es
order = sorted(named.items(), key=lambda x: x[1][0][0])
for r, (name, es) in zip(sorted(long, key=lambda r: r[3]), order):
    whole = r[2]; upto = [e for e in es if e[3] < whole - 1 or e[4] > 1]; best = again = 0
    for e in upto:
        if e[3] < best: again += 1
        best = max(best, min(e[3] + e[4], whole))
    print(f"RESULT long: length {whole}, sent at call {r[3]}, first text after {(r[4] or r[5]) - r[3]} calls, prompt tokens computed {sum(min(e[4], whole - e[3]) for e in upto if e[3] < whole)}, pieces {len(upto)}, fell back {again} times")
    print("PIECES (call seat source keep count want)", [e for e in upto][:24])
