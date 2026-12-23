import json, os, random, socket, subprocess, sys, threading, time
image, config, seats = sys.argv[1], sys.argv[2], int(sys.argv[3])
port = json.load(open(config))["port"]
def body(text, n, **more): return json.dumps({"messages": [{"role": "user", "content": text}], "max_tokens": n, "stream": True, **more}).encode()
def send(b):
    s = socket.create_connection(("127.0.0.1", port)); s.settimeout(120)
    s.sendall(b"POST /v1/chat/completions HTTP/1.1\r\nHost: x\r\nContent-Length: %d\r\n\r\n" % len(b) + b); return s
def drain(s, seen=None):
    got = b""
    while True:
        x = s.recv(65536)
        if not x: return got
        got += x
        if seen is not None: seen.append(time.time())
def ticks(w): return sum(map(int, open(f"/proc/{w}/stat").read().rsplit(")", 1)[1].split()[11:13]))
def watch(w, name, press):
    seen, got = [], []
    t = threading.Thread(target=lambda: got.append(drain(send(body("watched", 250)), seen))); t.start(); time.sleep(.3)
    a, c = time.time(), ticks(w); others = press(); t.join(); b = time.time(); used = (ticks(w) - c) / (b - a)
    codes = {}
    for o in others:
        o.join()
    for r in replies: codes[r] = codes.get(r, 0) + 1
    replies.clear()
    gaps = sorted(y - x for x, y in zip(seen, seen[1:])); whole = got[0].count(b"data: ") if got else 0
    print(f"{name}: watched reply {whole} events, {b - a:.1f}s, gap median {gaps[len(gaps) // 2] * 1000:.0f} ms, 99% {gaps[len(gaps) * 99 // 100] * 1000:.0f} ms, longest {gaps[-1] * 1000:.0f} ms, worker {used:.0f}% of a core, others {codes}", flush=True)
replies = []
def one(b):
    try: replies.append(drain(send(b))[9:12].decode() or "none")
    except OSError as e: replies.append(type(e).__name__)
def crowd(bodies):
    def press():
        ts = [threading.Thread(target=one, args=(b,)) for b in bodies]; [t.start() for t in ts]; return ts
    return press
server = subprocess.Popen(["./serve", image, config], stdout=subprocess.PIPE, text=True); server.stdout.readline()
w = subprocess.run(["pgrep", "-P", str(server.pid)], capture_output=True, text=True).stdout.split()[0]
rnd = random.Random(1); word = lambda: "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rnd.randint(2, 9)))
def text(size):
    out = ""
    while len(out) < size: out += word() + " "
    return out[:size]
watch(w, "alone", lambda: [])
n = min(seats - 1, 400)
watch(w, f"{n} short", crowd([body(text(40), 200) for _ in range(n)]))
for size in (5000, 50000): watch(w, f"{n} with settings of {size} bytes", crowd([body(text(40), 200, tenant=text(size)) for _ in range(n)]))
for many in (16, 128, 450): watch(w, f"{many} texts of 60000 bytes at once", crowd([body(text(60000), 1) for _ in range(many)]))
for many in (128, 450): watch(w, f"{many} times 60000 equal signs at once", crowd([body("=" * 60000, 1) for _ in range(many)]))
print("server", "alive" if server.poll() is None else f"ENDED {server.returncode}")
server.terminate(); print("exit", server.wait(100))
