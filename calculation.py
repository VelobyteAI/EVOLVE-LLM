"""real.py IMAGE KIND REPLY PLACES CALLABLE.json OUT.jsonl [CHATS] [SYSTEM_WORDS]
Raw bytes with time stamps while the clock runs, parsed after each round."""
import hashlib, json, os, random, selectors, shutil, signal, socket, subprocess, sys, tempfile, time
RUNS = os.path.dirname(os.path.abspath(__file__)); ROOT = "/home/swagshamman/Documents/EVOLVE-LLM/.worktrees/stores"
WORDS = "river stone garden letter window market bridge winter copper silent orange paper mountain engine harbor candle forest mirror button planet sugar thunder velvet anchor basket meadow pencil ribbon saddle temple".split()


def words(seed, n):
    pick = random.Random(str(seed))
    return " ".join(pick.choice(WORDS) for _ in range(n))


def request(model, messages, tokens):
    body = json.dumps({"model": model, "messages": messages, "max_tokens": tokens, "stream": True}).encode()
    return b"POST /v1/chat/completions HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n" % len(body) + body


def collect(port, requests, apart=0.003, patience=300):
    poll, marks, sent = selectors.DefaultSelector(), [[] for _ in requests], []
    left, waiting, began = len(requests), 0, time.monotonic()
    while left:
        now = time.monotonic()
        if waiting < len(requests) and now >= began + waiting * apart:
            s = socket.create_connection(("127.0.0.1", port)); sent.append(time.monotonic()); s.sendall(requests[waiting]); s.setblocking(False)
            poll.register(s, selectors.EVENT_READ, waiting); waiting += 1
            continue
        ready = poll.select(max(0, began + waiting * apart - now) if waiting < len(requests) else patience)
        if not ready and waiting == len(requests):
            raise SystemExit("nothing for %d s" % patience)
        for key, _ in ready:
            data = key.fileobj.recv(1 << 20); marks[key.data].append((time.monotonic(), data))
            if not data:
                poll.unregister(key.fileobj); key.fileobj.close(); left -= 1
    return sent, marks, time.monotonic() - began


def dechunk(raw):
    head, _, rest = raw.partition(b"\r\n\r\n")
    if not head.startswith(b"HTTP/1.1 200"):
        raise SystemExit(raw[:600].decode("utf-8", "replace"))
    if b"transfer-encoding: chunked" not in head.lower():
        return len(head) + 4, [(len(head) + 4, rest)]
    at, parts = len(head) + 4, []
    while True:
        end = raw.index(b"\r\n", at); size = int(raw[at:end], 16)
        if not size:
            return at, parts
        parts.append((end + 2, raw[end + 2 : end + 2 + size])); at = end + 4 + size


def read(sent, marks):
    raw = b"".join(d for _, d in marks); _, parts = dechunk(raw)
    ends, total = [], 0
    for t, d in marks:
        total += len(d); ends.append((total, t))
    body, where = b"".join(p for _, p in parts), []
    for at, p in parts:
        where.append((len(p), at))
    text, times, begin, which, base = "", [], 0, 0, 0
    for line in body.split(b"\n"):
        last = begin + len(line)
        while which < len(where) - 1 and last > base + where[which][0]:
            base += where[which][0]; which += 1
        place = where[which][1] + last - base
        if line.startswith(b"data: {"):
            part = json.loads(line[6:])["choices"][0]["delta"].get("content")
            if part:
                text += part; times.append(next(t for e, t in ends if e >= place))
        begin = last + 1
    return text, times, [t - sent for t in times[:1]], max([b - a for a, b in zip(times, times[1:])] or [0])


def talk(port, model, kind, reply, chats, system, counts, out, name):
    order, rules = random.Random(5), {"role": "system", "content": words("rules", system)}
    said = [[rules, {"role": "user", "content": words(("q", c, 0), 60)}] for c in range(chats)]
    for turn in range(4):
        who = list(range(chats)); order.shuffle(who)
        asked = [m if kind != "branches" or not turn or c % 2 else m[:-1] + [{"role": "user", "content": words(("b", c, turn), 60)}] for c, m in enumerate(said)]
        before = counts(); sent, marks, wall = collect(port, [request(model, asked[c], reply) for c in who]); after = counts()
        replies, first, gaps = [None] * chats, [], []
        for c, s, m in zip(who, sent, marks):
            replies[c], _, f, gap = read(s, m); first += f; gaps.append(gap)
        first.sort()
        row = {"engine": name, "kind": kind, "reply": reply, "turn": turn + 1, "wall": round(wall, 4), "first_median": round(first[len(first) // 2], 4) if first else None, "first_last": round(first[-1], 4) if first else None,
               "longest_gap": round(max(gaps), 4), "replies": hashlib.sha256(json.dumps(replies).encode()).hexdigest()[:16], **{k: round(after[k] - before.get(k, 0), 4) for k in after}}
        print(json.dumps(row), flush=True)
        if out:
            with open(out, "a") as f:
                f.write(json.dumps({**row, "texts": replies}) + "\n")
        for c in range(chats):
            if kind == "grows":
                said[c] = said[c][:1] + [{"role": "user", "content": said[c][1]["content"] + " " + words(("m", c, turn), 20)}]
            else:
                said[c] = said[c] + [{"role": "assistant", "content": replies[c]}, {"role": "user", "content": words(("q", c, turn + 1), 60)}]


def main(image, kind, reply, places, callable_config, out, chats=24, system=380):
    run = json.load(open(RUNS + "/shelf.json")); model = json.load(open(f"{ROOT}/models/{run['model']}.json"))["model"]
    with tempfile.TemporaryDirectory() as folder:
        copy, path = folder + "/image", folder + "/counts.json"; shutil.copytree(image, copy)
        config = {**json.load(open(callable_config)), "counts": path, "places": int(places)}
        with open(copy + "/callable.conf", "w") as f:
            f.write("\n".join([RUNS + "/process.so", json.dumps(config), "trusted", ""]))
        def counts():
            try:
                with open(path) as f:
                    return json.load(f)
            except FileNotFoundError:
                return {}
        server = subprocess.Popen([ROOT + "/serve", copy, RUNS + "/shelf.json"], stdout=subprocess.PIPE, text=True)
        try:
            if "ready" not in server.stdout.readline():
                raise SystemExit("the worker didn't start")
            collect(run["port"], [request(model, [{"role": "user", "content": words(("warm", i), n)}], 16) for i, n in enumerate((5, 30, 120, 400))], apart=0.5)
            talk(run["port"], model, kind, int(reply), int(chats), int(system), counts, out, os.path.basename(image.rstrip("/")))
        finally:
            server.send_signal(signal.SIGTERM); server.wait()


import threading
def serve(listener, chunked):
    def one(s):
        raw = b""
        while b"\r\n\r\n" not in raw: raw += s.recv(65536)
        head, _, body = raw.partition(b"\r\n\r\n"); size = int([l for l in head.split(b"\r\n") if l.startswith(b"Content-Length")][0].split()[1])
        while len(body) < size: body += s.recv(65536)
        last = json.loads(body)["messages"][-1]["content"]; pieces = ["", "first \u00e9", ' "quoted"\n', last[-7:], "end"]
        s.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nConnection: close\r\n" + (b"Transfer-Encoding: chunked\r\n" if chunked else b"") + b"\r\n")
        for n, p in enumerate(pieces):
            time.sleep([0.05, 0.05, 0.02, 0.2, 0.01][n]); d = b"data: " + json.dumps({"choices": [{"delta": {"content": p} if n else {"role": "assistant"}}]}).encode() + b"\n\n"
            d = b"%x\r\n" % len(d) + d + b"\r\n" if chunked else d; cut = len(d) // 2; s.sendall(d[:cut]); time.sleep(0.002); s.sendall(d[cut:])
        d = b"data: [DONE]\n\n"; s.sendall((b"%x\r\n" % len(d) + d + b"\r\n0\r\n\r\n") if chunked else d); s.close()
    while True:
        s, _ = listener.accept(); threading.Thread(target=one, args=(s,), daemon=True).start()
for chunked in (True, False):
    listener = socket.create_server(("127.0.0.1", 0)); threading.Thread(target=serve, args=(listener, chunked), daemon=True).start(); port = listener.getsockname()[1]
    sent, marks, wall = collect(port, [request("m", [{"role": "user", "content": f"question {i:03}"}], 5) for i in range(24)])
    rows = [read(s, m) for s, m in zip(sent, marks)]
    assert [r[0] for r in rows] == [f'first \u00e9 "quoted"\n' + f"question {i:03}"[-7:] + "end" for i in range(24)], rows[0]
    first = [r[2][0] for r in rows]; gaps = [r[3] for r in rows]; print("chunked" if chunked else "plain", "texts right; first text", round(min(first), 3), round(max(first), 3), "of 0.1; longest gap", round(min(gaps), 3), round(max(gaps), 3), "of 0.2; wall", round(wall, 3))
    for kind in ("chats", "branches", "grows"): talk(port, "m", kind, 5, 6, 20, lambda: {}, None, "stand-in")
