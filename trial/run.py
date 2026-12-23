"""Sends the same requests to today's worker and to the one that answers five kinds more, with a made-up model whose reply depends on every token of the prompt and on the settings."""
import collections, concurrent.futures, json, os, random, re, shutil, signal, socket, struct, subprocess, sys, tempfile, time
from pathlib import Path
today, new, count, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
damaged, latest, complete = "damaged" in sys.argv, "latest" in sys.argv, "complete" in sys.argv
root = Path(__file__).resolve().parent.parent
servers = []


def start(image, port, damage, slow=0):
    place = Path(tempfile.mkdtemp()) / "image"
    shutil.copytree(image, place)
    (place / "offline.verdict").chmod(0o755)
    config = {"command": ["python3", str(root / "callables/process/serve.py"), str(root / "trial/model.py")], "damaged": damage, "slow": slow, "ahead": "ahead" in sys.argv, "draw": 0 if "ahead" in sys.argv else 16, "log": str(place / "named")}
    (place / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps(config), "trusted"]))
    (place / "conf.json").write_text(json.dumps({**json.loads(Path(os.environ["SERVE_CONFIG"]).read_text()), "port": port}))
    p = subprocess.Popen([root / "serve", place, place / "conf.json"], stdout=subprocess.PIPE, stderr=open(place / "err", "w"), text=True)
    if "ready" not in p.stdout.readline():
        sys.exit("did not start: " + (place / "err").read_text()[-800:])
    servers.append(p)
    return port


def send(port, raw):
    with socket.create_connection(("127.0.0.1", port), timeout=120) as s:
        s.sendall(raw)
        out = b""
        while got := s.recv(65536):
            out += got
        return out


def pieces(r, port, raw):
    with socket.create_connection(("127.0.0.1", port), timeout=120) as s:
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        at = 0
        while at < len(raw):
            step = r.choice([1, 2, 7, 40, 400])
            s.sendall(raw[at : at + step])
            at += step
            time.sleep(0.001)
        out = b""
        while got := s.recv(65536):
            out += got
        return out


def leave(r, port, raw):
    with socket.create_connection(("127.0.0.1", port), timeout=120) as s:
        s.sendall(raw if r.random() < 0.7 else raw[: r.randrange(len(raw))])
        time.sleep(r.choice([0, 0.002, 0.02]))
        if r.random() < 0.5:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))


class Raw(str):
    pass


def http(body):
    body = body.encode()
    return b"POST /v1/chat/completions HTTP/1.1\r\nHost: a\r\nContent-Length: %d\r\n\r\n" % len(body) + body


def written(r, d):
    items = list(d.items())
    r.shuffle(items)
    ascii = r.random() < 0.5
    show = lambda v: v if isinstance(v, Raw) else json.dumps(v, ensure_ascii=ascii)
    return "{" + r.choice([",", ", ", " ,\n"]).join(show(k) + r.choice([":", ": "]) + show(v) for k, v in items) + "}"


def plain(wire):
    head, _, body = wire.partition(b"\r\n\r\n")
    size = re.search(rb"Content-Length: (\d+)", head)
    if size and int(size[1]) != len(body):
        return b"WRONG LENGTH " + wire
    body = re.sub(rb'"id":"[^"]*"', b'"id":""', body)
    return re.sub(rb"Content-Length: \d+", b"", head) + b"\n" + re.sub(rb'"created":\d+', b'"created":0', body)


def read(wire):
    head, _, body = wire.partition(b"\r\n\r\n")
    status = int(head.split()[1])
    if status != 200:
        return status, plain(wire), None, None
    if b"text/event-stream" not in head:
        c = json.loads(body)
        return status, c["choices"][0]["message"], c["choices"][0]["finish_reason"], c["usage"]
    if b"chunked" in head.lower():
        whole, rest = b"", body
        while rest:
            size, _, rest = rest.partition(b"\r\n")
            whole, rest = whole + rest[: int(size, 16)], rest[int(size, 16) + 2 :]
        body = whole
    lines = [l[6:] for l in body.split(b"\n") if l.startswith(b"data: ")]
    text, why, usage = {}, None, None
    assert lines[-1].strip() == b"[DONE]", lines[-1]
    for line in lines[:-1]:
        c = json.loads(line)
        for k, v in c["choices"][0]["delta"].items():
            text[k] = text.get(k, "") + v if v is not None and k != "role" else v if v is not None else text.get(k)
        why = c["choices"][0]["finish_reason"] or why
        usage = c.get("usage") or usage
    return status, text, why, usage


W = ["the", "weather", " is", "\n", "Paris", "21°C", "한국어", "中文", "\U0001f600", '"q"', "\\n", "{", "}", "x+1;", "é", "e\u0301", "  ", "12345", "<tag>", "\t"]


def words(r, most):
    return "".join(r.choice(W) + r.choice(["", " "]) for _ in range(r.randrange(1, most)))


STOP, SHOW, THINK, TOOLS = "up to 32 texts, each of 1 to 64 bytes", "must be true or false", "with the value false", "does not support `tools`"
WRONG = [("stop", STOP, v) for v in (["a"] * 33, "x" * 65, ["a", "é" * 33], ["a", ""], ["a", 1], ["a", None], 7, {"a": 1}, Raw('"\\ud800"'), Raw('["a","\\q"]'))]
WRONG += [("include_reasoning", SHOW, v) for v in ("no", 1, "true", [1])]
WRONG += [("chat_template_kwargs", THINK, v) for v in ({"enable_thinking": True}, {"enable_thinking": None}, {"enable_thinking": False, "x": 1}, {"thinking": False}, True, [1])]
WRONG += [("tools", TOOLS, v) for v in ([{"type": "function", "function": {"name": "f"}}], {"a": 1}, True)]
OTHER = [("frobnicate", 1), ("top_p", 0.5), ("n", 2), ("temperature", "hot"), ("model", "other"), ("messages", []), ("messages", [{"role": "robot", "content": "x"}]), ("max_tokens", 5000), ("max_tokens", "a"), ("logprobs", True), ("stream", 3)]


def fits(t):
    return 1 <= len(t.encode()) <= 64


def cut(text, stops):
    data = text.encode()
    found = [(data.find(s.encode()), at, len(s.encode())) for at, s in enumerate(stops) if s.encode() in data]
    if not found:
        return None
    if complete:
        return data[: min((i + size, at, i) for i, at, size in found)[2]].decode(errors="replace")
    return data[: (max if latest else min)(found)[0]].decode(errors="replace")


def one(i):
    r = random.Random(f"{seed} {i}")
    out = []

    def say(kind, why):
        out.append((kind, why))

    talk = [{"role": "system", "content": words(r, 12)}] if r.random() < 0.3 else []
    for _ in range(r.randrange(3)):
        talk += [{"role": "user", "content": words(r, 20)}, {"role": "assistant", "content": words(r, 20)}]
    talk.append({"role": "user", "content": f"{i} " + words(r, 30)})
    b = {"messages": talk}
    if r.random() < 0.4:
        b["temperature"] = r.choice([0, 0.7, 1.5])
    if r.random() < 0.5:
        b[r.choice(["max_tokens", "max_completion_tokens"])] = r.choice([1, 5, 30, 200])
    if r.random() < 0.3:
        b["stream"] = True
    if r.random() < 0.2:
        b["tools"] = r.choice([None, []])
    base = read(send(A, http(written(r, b))))
    if base[0] != 200:
        return [("base", base[1])]
    text = base[1].get("content") or ""

    def piece():
        for _ in range(20):
            if len(text) > 2 and r.random() < 0.5:
                at = r.randrange(len(text))
                t = text[at : at + r.randrange(1, 9)]
            else:
                t = words(r, 6)
            if fits(t):
                return t
        return "END"

    same = {**b}
    if r.random() < 0.5:
        s = piece()
        if len(json.dumps(s)) <= 60:
            same["stop"] = s if r.random() < 0.5 else [s]
    if r.random() < 0.5:
        same["include_reasoning"] = r.choice([False, None])
    if r.random() < 0.3:
        same["chat_template_kwargs"] = r.choice([None, {}])
    if r.random() < 0.3:
        same["parallel_tool_calls"] = True
    raw = http(written(r, same))
    one, two = send(A, raw), send(B, raw)
    x, y = read(one), read(two)
    say("accepted today" if x[0] == 200 else "refused today, not ours", None if (x == y if same.get("stream") else plain(one) == plain(two)) else (raw, one[-500:], two[-500:]))

    f, stops, kinds = {}, [], r.sample(["stops", "long", "space", "show", "think"], r.choice([1, 1, 2]))
    kinds = [k for k in kinds if k not in ("stops", "long", "space") or k == next(q for q in kinds if q in ("stops", "long", "space"))]
    if "stops" in kinds:
        stops = f["stop"] = [piece() for _ in range(r.choice([2, 3, 32]))]
    if "long" in kinds:
        at = r.randrange(max(1, len(text)))
        t = text[at : at + 12]
        while not fits(t):
            t = "é" * 12
        w = '"' + "".join("".join("\\u%04x" % int.from_bytes(c.encode("utf-16-be")[j : j + 2], "big") for j in range(0, len(c.encode("utf-16-be")), 2)) for c in t) + '"'
        if len(w) > 66:
            stops, f["stop"] = [t], Raw(w if r.random() < 0.5 else "[ " + w + "]")
        else:
            stops = f["stop"] = ["é", t]
    if "space" in kinds:
        f["stop"] = Raw("[" + r.choice([" ", "\n", " \t"]) + "]")
    if "show" in kinds:
        f["include_reasoning"] = True
    if "think" in kinds:
        f["chat_template_kwargs"] = r.choice([{"enable_thinking": False}, Raw("{ }"), Raw('{"enable_thinking" : false}')])
    good = {**b, **f}
    raw = http(written(r, good))
    old, got = read(send(A, raw)), read(send(B, raw))
    kind = "five: " + "+".join(sorted(kinds))
    ends = cut(text, stops)
    if old[0] == 200:
        say(kind, ("today answers it", raw))
    elif got[0] != 200:
        say(kind, (raw, got))
    elif ends is None:
        say(kind, None if got == base else ("reply", raw, base, got))
    else:
        rest = {k: v for k, v in base[1].items() if k != "content"} == {k: v for k, v in got[1].items() if k != "content"}
        say(kind + " (ended)", None if rest and (got[1].get("content") or "") == ends and got[2] == "stop" else ("end", raw, stops, base, got))

    if len(text) > 12 and b.get("stream") is None:
        at = r.randrange(len(text) - 9)
        whole, inner, last = text[at : at + 8], text[at + 3 : at + 5], text[at + 7 : at + 8]
        for pair in r.sample([[whole, inner], [inner, whole], [whole, last], [last, whole]], 2):
            raw = http(written(r, {**b, "stop": pair}))
            got = read(send(B, raw))
            say("stop texts that overlap", None if (got[1].get("content") or "", got[2]) == (cut(text, pair), "stop") else (raw, base, got))
    if r.random() < 0.3:
        raw = http(written(r, good))
        one, two = pieces(r, B, raw), send(B, raw)
        say("a stream in pieces" if good.get("stream") else "in pieces", None if (read(one) == read(two) if good.get("stream") else plain(one) == plain(two)) else (raw, one[-500:], two[-500:]))
    if r.random() < 0.3:
        leave(r, B, http(written(r, r.choice([good, b]))))
        say("a client that hangs up", None)

    name, why, v = r.choice(WRONG)
    h = {**good, name: v}
    if r.random() < 0.3:
        h.update([r.choice(OTHER)])
    raw = http(written(r, h))
    one, two = send(A, raw), send(B, raw)
    e = json.loads(two.partition(b"\r\n\r\n")[2])
    ok = b" 400 " in two.split(b"\r\n")[0] and "error" in e and e["error"]["param"] == name and why in e["error"]["message"] and b" 200 " not in one.split(b"\r\n")[0]
    say("refused with a reason: " + name, None if ok and not plain(two).startswith(b"WRONG") else (raw, one[-300:], two[-300:]))

    h = {**good}
    h.update([r.choice(OTHER)])
    raw = http(written(r, h))
    one, two = send(A, raw), send(B, raw)
    say("refused as today", None if plain(one) == plain(two) and b" 200 " not in one.split(b"\r\n")[0] else (raw, one[-300:], two[-300:]))
    return out


def flood():
    """More clients than the gate lets wait. Each gets the reply that it gets alone, or the refusal."""
    r = random.Random(seed)
    asked = []
    for i in range(count):
        b = {"messages": [{"role": "user", "content": f"{i} " + words(r, 30)}], "stream": r.random() < 0.3}
        k = r.randrange(5)
        b.update([{}, {"stop": ["e", "a", "the"]}, {"include_reasoning": True}, {"chat_template_kwargs": {"enable_thinking": True}}, {"frobnicate": 1}][k])
        asked.append((k, http(json.dumps(b))))
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        alone = list(pool.map(lambda x: send(A, x[1]), asked))
    with concurrent.futures.ThreadPoolExecutor(40) as pool:
        full = list(pool.map(lambda x: send(B, x[1]), asked))
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        after = list(pool.map(lambda x: send(B, x[1]), asked))
    seen, bad, page = collections.Counter(), 0, set()
    for (k, raw), one_, two_, three in zip(asked, alone, full, after):
        kind = ["plain", "stops", "reasoning", "a value not served", "a field unknown"][k]
        x, y, z = read(one_), read(two_), read(three)
        seen[f"{kind}: {y[0]} in the crowd"] += 1
        if y[0] == 429:
            page.add(two_)
        if (y != x and y[0] != 429) or z != x or x[0] != (400 if k > 2 else 200):
            bad += 1
            print("DIFFERENT", kind, one_[-300:], two_[-300:], three[-300:])
    for kind in sorted(seen):
        print(f"{seen[kind]:6} {kind}")
    print("the refusals", page)
    print("flood", count, "different", bad)
    return bad or not page


A, B = start(today, 18377, 0), start(new, 18378, int(damaged), 0.005 if "flood" in sys.argv else 0)
if "flood" in sys.argv:
    try:
        failed = flood()
    finally:
        for p in servers:
            p.send_signal(signal.SIGINT)
        codes = [p.wait(60) for p in servers]
    print("exits", codes)
    sys.exit(1 if failed or any(codes) else 0)
seen, wrong, shown = collections.Counter(), collections.Counter(), 0
try:
    for raw in (b"GET /health HTTP/1.1\r\n\r\n", b"GET /v1/models HTTP/1.1\r\n\r\n", b"POST /x HTTP/1.1\r\nContent-Length: 2\r\n\r\n{}", http('{"model":'), http("[]")):
        seen["pages and broken ones"] += 1
        one_, two_ = send(A, raw), send(B, raw)
        if plain(one_) != plain(two_):
            wrong["pages and broken ones"] += 1
            print(raw, one_, two_)
    for told, stops, begins, completes in ((" doing Log", [" doing L", "in"], "", " do"), ("the END.", ["END", "D"], "the ", "the "), ("the END.", ["D", "END"], "the ", "the EN"), ("a CD", ["END", "D"], "a C", "a C")):
        for stream in (False, True):
            body = {"messages": [{"role": "user", "content": "7777\n" + told}], "stream": stream}
            x, y = read(send(B, http(json.dumps(body)))), read(send(B, http(json.dumps({**body, "stop": stops}))))
            seen["the four texts"] += 1
            if (x[1].get("content"), y[1].get("content") or "", y[2]) != (told, completes if complete else begins, "stop"):
                wrong["the four texts"] += 1
                print("DIFFERENT the four texts", stops, x, y)
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for told in pool.map(one, range(count)):
            for kind, why in told:
                seen[kind] += 1
                if why is not None:
                    wrong[kind] += 1
                    shown += 1
                    if shown <= 12:
                        print("DIFFERENT", kind, str(why)[-1500:])
finally:
    for p in servers:
        p.send_signal(signal.SIGINT)
    codes = [p.wait(60) for p in servers]
named = [int(((p.args[1] / "named").read_text().split() or ["0"])[-1]) if (p.args[1] / "named").exists() else 0 for p in servers]
print("tokens fed before they were told: today's worker", named[0], "the new one", named[1])
if "ahead" in sys.argv and not all(named):
    wrong["nothing went ahead"] += 1
print("exits", codes)
if any(codes):
    wrong["exits"] += 1
for kind in sorted(seen):
    print(f"{seen[kind]:6} {kind}" + (f"   DIFFERENT {wrong[kind]}" if wrong[kind] else ""))
print("requests", sum(seen.values()), "different", sum(wrong.values()))
sys.exit(0 if bool(sum(wrong.values())) == (damaged or latest or "differs" in sys.argv) else 1)
