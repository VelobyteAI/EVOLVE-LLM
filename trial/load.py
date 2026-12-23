import http.client, json, struct, subprocess, sys, signal, threading, time
from pathlib import Path
image, config = Path(sys.argv[1]), sys.argv[2]
port = json.loads(Path(config).read_text())["port"]; model = json.loads(Path("models/qwen3.json").read_text())["model"]
server = subprocess.Popen(["./serve", str(image), config], stdout=subprocess.PIPE, text=True)
if "ready" not in server.stdout.readline(): raise SystemExit("the worker did not start")
trace = lambda: (image / "trace").read_text().splitlines()
prompt = "Tell me about the old bridge. " * 12
def ask(salt, text=prompt, most=6):
    body = {"model": model, "messages": [{"role": "user", "content": text}], "max_tokens": most, "temperature": 0}
    if salt is not None: body["cache_salt"] = salt
    link = http.client.HTTPConnection("127.0.0.1", port, timeout=60); link.request("POST", "/v1/chat/completions", json.dumps(body))
    r = link.getresponse(); d = json.loads(r.read()); return r.status, (d["choices"][0]["message"]["content"], d["usage"]["prompt_tokens"]) if r.status == 200 else d
def one(name, salt, **more):
    before = len(trace()); status, reply = ask(salt, **more); new = trace()[before:]
    first = [int(x) for x in new[0].split("|")[0].split()] if new else None
    print(f"RESULT {name}: {status}, prompt {reply[1] if status == 200 else reply}, kept in the first call {first[3] if first else '-'}, computed {first[4] if first else '-'}, sequence {first[1] if first else '-'}")
    return reply[0] if status == 200 else None
r = [one("ann", "ann"), one("ann again", "ann"), one("bob, same prompt", "bob"), one("bob again", "bob"), one("no salt", None), one("no salt again", None), one("ann, third time", "ann"), one("empty salt", ""), one("salt written with an escape", "a\u00e9")]
print("RESULT replies alike", len(set(r)) == 1)
one("a number as salt", 5)
time.sleep(0.5); before = len(trace()); got = []
ts = [threading.Thread(target=lambda s=s: got.append(ask(s, "Once upon a time there was a ferry on the river. " * 15))) for s in ["cleo", "dora", "cleo", "dora", None, "cleo"]]
[t.start() for t in ts]; [t.join() for t in ts]
print("RESULT six at once: whole", sum(g[0] == 200 for g in got), "alike", len({g[1][0] for g in got if g[0] == 200}) == 1)
# replay the trace: whoever keeps something takes it from a sequence last written under the same salt
owner, wrong, kept = {}, 0, 0
for l in trace():
    head, words = l.split("|"); call, seat, source, keep, count = map(int, head.split()); words = words.strip()
    if keep: kept += 1; wrong += owner.get(source) != words
    owner[seat] = words
print("RESULT entries", len(trace()), "with something kept", kept, "from a sequence with another salt", wrong)
print("\n".join("TRACE " + l for l in trace()[:14]))
server.send_signal(signal.SIGTERM); server.wait(); t = struct.unpack("=8Q", (image / "report").read_bytes()); print("RESULT exit", server.returncode, "failed calls", t[6])
