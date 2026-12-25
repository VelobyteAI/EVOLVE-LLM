"""The same requests to the worker with plenty of memory and to one whose sequences share a tight one."""
import collections, concurrent.futures, json, os, random, re, shutil, signal, socket, subprocess, sys, tempfile, time
from pathlib import Path

plenty, tight, count, seed, need, damage = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6] if len(sys.argv) > 6 else ""
here = Path(__file__).resolve().parent
_argv, sys.argv = sys.argv, ["tools.py", plenty, tight, str(count), str(seed)]
exec(compile((here / "tools.py").read_text().split("(A, _), (B, place) = start(")[0], str(here / "tools.py"), "exec"))
WHOLE, AT_ONCE = 2560, 24
damage = _argv[6] if len(_argv) > 6 else ""
scripts = Path(tempfile.mkdtemp())


def begin(image, port, more):
    place = Path(tempfile.mkdtemp()) / "image"
    shutil.copytree(image, place)
    (place / "offline.verdict").chmod(0o755)
    config = {"command": ["python3", str(root / "callables/process/serve.py"), str(here / "shared_model.py")], "budget": 65536, "draw": 16, "scripts": str(scripts), "log": str(place / "seen"), **more}
    (place / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps(config), "trusted"]))
    (place / "conf.json").write_text(json.dumps({**conf, "port": port, "capacity": 16}))
    p = subprocess.Popen([root / "serve", place, place / "conf.json"], stdout=subprocess.PIPE, stderr=open(place / "err", "w"), text=True)
    line = p.stdout.readline()
    while line and not line.startswith("ready"):
        line = p.stdout.readline()
    if not line:
        sys.exit("did not start: " + (place / "err").read_text()[-800:])
    servers.append(p)
    return port, place


def posted(path, body):
    body = body.encode()
    return b"POST %s HTTP/1.1\r\nHost: a\r\nContent-Length: %d\r\n\r\n" % (path.encode(), len(body)) + body


def told(wire):
    """What a client has in the end: status, text, calls, reason and usage. The IDs are the server's own."""
    head, _, body = wire.partition(b"\r\n\r\n")
    status = int(head.split()[1])
    if status != 200 or b"text/event-stream" not in head:
        if status != 200:
            return status, plain(wire).decode(errors="replace")
        c = json.loads(body)
        one = c["choices"][0]
        m = one.get("message", {})
        return status, m.get("content") or one.get("text") or "", [(x["function"]["name"], x["function"]["arguments"]) for x in m.get("tool_calls") or []], one["finish_reason"], c["usage"], "whole"
    if b"chunked" in head.lower():
        joined, rest = b"", body
        while rest:
            size, _, rest = rest.partition(b"\r\n")
            joined, rest = joined + rest[: int(size, 16)], rest[int(size, 16) + 2 :]
        body = joined
    lines = [l[6:] for l in body.split(b"\n") if l.startswith(b"data: ")]
    if not lines or lines[-1].strip() != b"[DONE]":
        return status, "the stream has no end", wire[-300:]
    text, calls, why, usage = "", {}, None, None
    for line in lines[:-1]:
        c = json.loads(line)
        usage = c.get("usage") or usage
        for one in c["choices"][:1]:
            d = one.get("delta", {})
            text += d.get("content") or one.get("text") or ""
            for x in d.get("tool_calls") or []:
                calls.setdefault(x["index"], [x["function"]["name"], ""] if x["function"].get("name") else ["?", ""])
                calls[x["index"]][1] += x["function"].get("arguments") or ""
            why = one["finish_reason"] or why
    return status, text, [tuple(x) for x in calls.values()], why, usage, "streamed"


def long_words(r, least, most):
    text = ""
    while len(text) < least:
        text += words(r, 40)
    return safe(text)[:most]


def json_text(r):
    return spaced(r, {f"field{n}": r.choice([long_words(r, 20, 120), value(r, 2), [value(r, 1) for _ in range(5)]]) for n in range(r.randrange(3, 12))})


def request(i):
    """One request, what the model is to say, and what the whole reply is if nothing ends it early."""
    r = random.Random(f"shared {seed} {i}")
    kind = r.choice(["tools", "tools", "JSON", "JSON", "completion", "plain"])
    if kind == "tools":
        text = r.choice(["\n", "", " "]).join(a_call(r) if r.random() < 0.7 else '<tool_call>\n{"name": "f", "arguments": ' + json_text(r) + "}\n</tool_call>" if r.random() < 0.7 else long_words(r, 20, 200) for _ in range(r.randrange(1, 5)))
    else:
        text = safe(json_text(r)) if kind == "JSON" else long_words(r, 100, 900)
    said = ids_of(text)[:700]
    text = words_of.decode(said, skip_special_tokens=False)
    (scripts / str(i)).write_text(json.dumps(said))
    b = {"stream": r.random() < 0.5, "max_tokens": min(1024, len(said) + r.choice([1, 1, 60, 300]))}
    short = r.random() < 0.25 and len(said) > 1
    if short:
        b["max_tokens"] = r.randrange(1, len(said))
    if b["stream"] and r.random() < 0.5:
        b["stream_options"] = {"include_usage": True}
    if kind == "completion":
        b["prompt"] = long_words(r, 1, r.choice([5, 400])).replace("8", "").replace("#", "") + f"\n8888\n{i}#"
    else:
        b["messages"] = [{"role": "user", "content": long_words(r, 1, r.choice([5, 400])).replace("8", "")}, {"role": "assistant", "content": "x"}] if r.random() < 0.3 else []
        b["messages"].append({"role": "user", "content": f"8888\n{i}"})
    if kind == "tools":
        b["tools"] = some_tools(r)
    if kind == "JSON":
        b["response_format"] = r.choice([{"type": "json_object"}, {"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "object"}}}])
    stopped = r.random() < 0.25 and len(text) > 40
    if stopped:
        stops = [text[at : at + r.randrange(3, 9)] for at in (r.randrange(len(text) // 3, len(text) - 9) for _ in range(r.choice([1, 2, 3])))]
        b["stop"] = stops[0] if kind == "completion" else stops
    if "\ufffd" in text:
        return None
    raw = posted("/v1/completions" if kind == "completion" else "/v1/chat/completions", written(r, b))
    ends = "cut by max_tokens" if short else "with stop texts" if stopped else "to the end"
    leaves = r.random() < 0.06
    return kind, ends, b["stream"], raw, text if ends == "to the end" and kind in ("JSON", "completion", "plain") else None, leaves


def hang_up(port, raw):
    with socket.create_connection(("127.0.0.1", port), 120) as s:
        s.sendall(raw)
        s.recv(200)


def everything(port, asked):
    begun = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(AT_ONCE) as pool:
        out = list(pool.map(lambda q: q and (hang_up(port, q[3]) if q[5] else told(send(port, q[3]))), asked))
    print(f"   {time.monotonic() - begun:.0f} s", flush=True)
    return out


asked = [request(i) for i in range(count)]
(A, there), (B, place) = begin(plenty, 18377, {}), begin(tight, 18378, {"whole": WHOLE, **({"damaged": 1} if damage else {})})
seen, wrong, shown, answered = collections.Counter(), collections.Counter(), 0, 0
try:
    first, second = everything(A, asked), everything(B, asked)
    for _ in range(25):
        send(B, http(json.dumps({"messages": [{"role": "user", "content": "hi"}], "max_tokens": 1})))
finally:
    for p in servers:
        p.send_signal(signal.SIGINT)
    codes = [p.wait(120) for p in servers]
for q, one, two in zip(asked, first, second):
    if not q or q[5]:
        seen["left out, or the client hung up"] += 1
        continue
    kind, ends, stream, raw, text, _ = q
    name = f"{kind}, {ends}, " + ("streamed" if stream else "whole")
    seen[name] += 1
    answered += one[0] == 200
    right = one[0] == 200 and (text is None or (one[1] == text and one[3] == "stop"))
    if one != two or not right:
        wrong[name] += 1
        shown += 1
        if shown <= 6 and not damage:
            print("DIFFERENT" if one != two else "NOT AS THE MODEL SAID IT", name, str(raw)[-300:], str(one)[-700:], str(two)[-700:], sep="\n    ")
counts = json.loads((place / "seen").read_text())
print("exits", codes, "answered", answered)
for name in sorted(seen):
    print(f"{seen[name]:6} {name}" + (f"   DIFFERENT {wrong[name]}" if wrong[name] else ""))
print("the tight worker's callable:", json.dumps(counts))
print("the other one's:", (there / "seen").read_text())
least = 1 if damage else 20
enough = counts["given back"] >= 50 if need == "idle" else min(counts["resumed inside a call"], counts["resumed inside JSON"]) >= least
if not enough:
    print("TOO LITTLE WAS GIVEN BACK, so this shows nothing")
fine = not any(codes) and enough and (bool(wrong) == bool(damage))
print("requests", sum(seen.values()), "different", sum(wrong.values()), "RIGHT" if fine else "NOT RIGHT")
sys.exit(0 if fine else 1)
