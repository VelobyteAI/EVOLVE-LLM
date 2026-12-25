"""Asks two workers, today's and one with completions, with a made-up model and made-up texts."""
import atexit, collections, concurrent.futures, json, os, random, re, shutil, signal, socket, subprocess, sys, tempfile, time
from pathlib import Path
from tokenizers import Tokenizer
sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import END, next_token

today, new, count, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
damage = sys.argv[5] if len(sys.argv) > 5 else ""
root = Path(__file__).resolve().parent.parent
conf = json.loads(Path(os.environ["SERVE_CONFIG"]).read_text())
assets = Path(conf["assets"]).expanduser()
words_of = Tokenizer.from_file(str(assets / "tokenizer.json"))
model = json.loads((root / "models" / (conf["model"] + ".json")).read_text())["model"]
good = [i for i in range(1000, 4000) if "\ufffd" not in words_of.decode([i]) and words_of.decode([i])]
good += [i for t in ["한국어", "中文", "é", '"', "\\", "\n", "\t", "</b>", "😀"] for i in words_of.encode(t).ids if "\ufffd" not in words_of.decode([i])] * 40
servers, THOUGHT = [], []
atexit.register(lambda: [p.kill() for p in servers if p.poll() is None])


def start(image, port, bad):
    place = Path(tempfile.mkdtemp()) / "image"
    shutil.copytree(image, place)
    (place / "offline.verdict").chmod(0o755)
    (place / "good").write_text(json.dumps(good))
    config = {"command": ["python3", str(root / "callables/process/serve.py"), str(root / "trial/model.py")], "damaged": bad, "good": str(place / "good")}
    (place / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps(config), "trusted"]))
    (place / "conf.json").write_text(json.dumps({**conf, "port": port}))
    p = subprocess.Popen([root / "serve", place, place / "conf.json"], stdout=subprocess.PIPE, stderr=open(place / "err", "w"), text=True)
    if "ready" not in p.stdout.readline():
        sys.exit("did not start: " + (place / "err").read_text()[-800:])
    servers.append(p)
    return port


def send(port, raw, cuts=()):
    with socket.create_connection(("127.0.0.1", port), timeout=120) as s:
        at = [0, *sorted(cuts), len(raw)]
        for a, b in zip(at, at[1:]):
            s.sendall(raw[a:b])
            if cuts:
                time.sleep(0.002)
        out = b""
        while got := s.recv(65536):
            out += got
        return out


def http(path, body):
    body = body.encode()
    return b"POST %s HTTP/1.1\r\nHost: a\r\nContent-Length: %d\r\n\r\n" % (path.encode(), len(body)) + body


def split(wire):
    head, _, body = wire.partition(b"\r\n\r\n")
    size = re.search(rb"Content-Length: (\d+)", head)
    assert not size or int(size[1]) == len(body), "wrong length"
    if b"chunked" in head.lower():
        whole, rest = b"", body
        while rest:
            size, _, rest = rest.partition(b"\r\n")
            whole, rest = whole + rest[: int(size, 16)], rest[int(size, 16) + 2 :]
        body = whole
    return int(head.split()[1]), head, body


def plain(wire):
    _, head, body = split(wire)
    head = re.sub(rb"Content-Length: \d+", b"", head)
    return head + b"\n" + re.sub(rb'"created":\d+', b'"created":0', re.sub(rb'"id":"[^"]*"', b'"id":""', body))


def read(wire, counted):
    status, head, body = split(wire)
    assert status == 200, (status, body[:300])
    if b"text/event-stream" not in head:
        c = json.loads(body)
        one = c["choices"]
        assert c["object"] == "text_completion" and c["id"].startswith("cmpl-") and len(one) == 1 and one[0]["index"] == 0 and one[0]["logprobs"] is None, c
        assert set(one[0]) == {"index", "text", "logprobs", "finish_reason"} and set(c) == {"id", "object", "created", "model", "choices", "usage"}, c
        return one[0]["text"], one[0]["finish_reason"], c["usage"], c["model"]
    parts = body.decode().split("\n\n")
    assert parts[-1] == "" and parts[-2] == "data: [DONE]" and all(p.startswith("data: ") for p in parts[:-1]), parts[-3:]
    seen = [json.loads(p[6:]) for p in parts[:-2]]
    assert len({(c["id"], c["object"], c["created"], c["model"]) for c in seen}) == 1 and seen[0]["object"] == "text_completion" and seen[0]["id"].startswith("cmpl-")
    usage = None
    if counted:
        last = seen.pop()
        assert last["choices"] == [], last
        usage = last["usage"]
    assert all("usage" not in c and len(c["choices"]) == 1 for c in seen)
    why = [c["choices"][0]["finish_reason"] for c in seen]
    assert why[-1] and not any(why[:-1]), why
    return "".join(c["choices"][0]["text"] for c in seen), why[-1], usage, seen[0]["model"]


W = ["the", "weather", " is", "\n", "Paris", "21°C", "한국어", "中文", "\U0001f600", '"q"', "\\n", "{", "}", "x+1;", "é", "  ", "12345", "<tag>", "\t", "</b>", "<"]


def words(r, most):
    return "".join(r.choice(W) + r.choice(["", " "]) for _ in range(r.randrange(1, most)))


MARKS = [t.content for t in words_of.get_added_tokens_decoder().values()]


def marked(r, most):
    """A text with the model's own markers in it, whole and broken."""
    out = words(r, most)
    for _ in range(r.randrange(1, 6)):
        m = r.choice(MARKS)
        at = r.randrange(len(out) + 1)
        out = out[:at] + (m if r.random() < 0.8 else m[: r.randrange(1, len(m))] + r.choice(["", m])) + r.choice(["", "", "\n", " "]) + out[at:]
    return out


def written(r, d):
    items = list(d.items())
    r.shuffle(items)
    ascii = r.random() < 0.5
    show = lambda v: v[1] if isinstance(v, tuple) else json.dumps(v, ensure_ascii=ascii)
    return "{" + r.choice([",", ", ", " ,\n"]).join(json.dumps(k) + r.choice([":", ": "]) + show(v) for k, v in items) + "}"


def expected(ids, value, most, stop):
    whole, said = list(ids), []
    while True:
        y = next_token(whole + said, value, good)
        said.append(y)
        text = words_of.decode([x for x in said if x != END], skip_special_tokens=False)
        if stop and stop in text:
            return text[: text.index(stop)], "stop", len(said)
        if y == END:
            return text, "stop", len(said)
        if len(said) == most:
            return text, "length", len(said)


def one(i):
    r = random.Random(f"completion {seed} {i}")
    prompt = marked(r, 20) if r.random() < 0.5 else words(r, 30) if r.random() < 0.95 else "a" * r.randrange(1, 9)
    ids = words_of.encode(prompt, add_special_tokens=False).ids
    b, value, most, stop, counted = {"prompt": prompt}, "", 16, None, False
    if r.random() < 0.7:
        most = r.randrange(1, 60)
        b["max_tokens"] = most
    if r.random() < 0.5:
        value = r.choice(["0", "0.0", "0.5", "1", "1.25"])
        b["temperature"] = ("raw", value)
    if r.random() < 0.6:
        b["stream"] = r.random() < 0.9
    if b.get("stream"):
        counted = r.random() < 0.6
        if counted or r.random() < 0.3:
            b["stream_options"] = {"include_usage": counted}
    if r.random() < 0.3:
        stop = r.choice(["a", "e", " t", "in", "é"])
        b["stop"] = stop if r.random() < 0.5 else [stop]
    if r.random() < 0.5:
        b["model"] = model
    for name, v in [("best_of", 1), ("n", 1), ("logprobs", None), ("echo", False), ("suffix", None), ("repetition_penalty", 1.0), ("user", "x"), ("tools", None), ("frequency_penalty", 0), ("top_logprobs", None)]:
        if r.random() < 0.15:
            b[name] = v
    raw = http("/v1/completions", written(r, b))
    cuts = [r.randrange(1, len(raw)) for _ in range(r.randrange(1, 4))] if r.random() < 0.4 else ()
    text, why, said = expected(ids, value, most, stop)
    if damage == "text":
        text += " "
    try:
        got = read(send(B, raw, cuts), counted)
    except Exception as e:
        return "completion", f"{type(e).__name__} {e}"[:900] + f" {b}"
    usage = {"prompt_tokens": len(ids), "completion_tokens": said, "total_tokens": len(ids) + said}
    if "<think>" in text or "</think>" in text:
        THOUGHT.append(i)
    want = (text, why, usage if counted or not b.get("stream") else None, model)
    return "completion", None if got == want else f"{b}: {got} and not {want}"


REFUSED = [
    ("prompt", {"prompt": ["a", "b"]}), ("prompt", {"prompt": ["a"]}), ("prompt", {"prompt": [1, 2]}), ("prompt", {"prompt": ""}), ("prompt", {"prompt": None}), ("prompt", {}),
    ("messages", {"prompt": "a", "messages": [{"role": "user", "content": "a"}]}),
    ("tools", {"prompt": "a", "tools": [{"type": "function", "function": {"name": "f"}}]}), ("tool_choice", {"prompt": "a", "tool_choice": "auto"}), ("echo", {"prompt": "a", "echo": True}),
    ("suffix", {"prompt": "a", "suffix": "b"}), ("logprobs", {"prompt": "a", "logprobs": 0}), ("logprobs", {"prompt": "a", "logprobs": 3}), ("best_of", {"prompt": "a", "best_of": 2}), ("n", {"prompt": "a", "n": 2}),
    ("max_completion_tokens", {"prompt": "a", "max_completion_tokens": 3}), ("ignore_eos", {"prompt": "a", "ignore_eos": True}), ("return_token_ids", {"prompt": "a", "return_token_ids": True}),
    ("max_tokens", {"prompt": "a", "max_tokens": 0}), ("max_tokens", {"prompt": "a", "max_tokens": -1}), ("temperature", {"prompt": "a", "temperature": "x"}), ("stream", {"prompt": "a", "stream": "yes"}),
    ("something", {"prompt": "a", "something": 1}), ("stop", {"prompt": "a", "stop": ["a", "b"]}), ("response_format", {"prompt": "a", "response_format": {"type": "json_object"}}),
]


def refusals():
    out = []
    for field, b in REFUSED:
        status, _, body = split(send(B, http("/v1/completions", json.dumps(b))))
        said = json.loads(body)["error"] if status == 400 else body[:200]
        ok = status == 400 and said["param"] == field
        if ok and field in ("prompt",):
            print("refused:", json.dumps(b)[:60], "->", said["message"][:140])
        out.append(("refusal", None if ok else f"{b}: {status} {said}"))
    for raw, status in [(http("/v1/completions", '{"prompt": "a"'), 400), (http("/v1/completions", '{"prompt": "a", "model": "other"}'), 404), (http("/v1/completion", '{"prompt": "a"}'), 404), (b"GET /v1/completions HTTP/1.1\r\nHost: a\r\n\r\n", 404),
                        (b"POST /v1/completions HTTP/1.1\r\nHost: a\r\n\r\n", 400), (http("/v1/completions", json.dumps({"prompt": "a b " * 1500})), 400)]:
        got, _, body = split(send(B, raw))
        out.append(("refusal", None if got == status else f"{raw[:80]}: {got} {body[:200]}"))
        if len(raw) > 5000:
            print("too long ->", body[-260:].decode())
    return out


def chat(i):
    r = random.Random(f"chat {seed} {i}")
    b = {"messages": [{"role": "user", "content": marked(r, 10) if r.random() < 0.2 else words(r, 20)}], "max_tokens": r.randrange(1, 40), "stream": r.random() < 0.5}
    if r.random() < 0.3:
        b["temperature"] = ("raw", "0.5")
    if r.random() < 0.3:
        b["stop"] = r.choice([["a", "e"], "a", ["in"]])
    if r.random() < 0.2:
        b[r.choice(["prompt", "echo", "n", "logprobs", "include_reasoning"])] = r.choice([1, True, "a", 2])
    raw = http("/v1/chat/completions", written(r, b)) if r.random() < 0.95 else r.choice([b"GET /v1/models HTTP/1.1\r\nHost: a\r\n\r\n", b"GET /health HTTP/1.1\r\n\r\n", b"GET /x HTTP/1.1\r\n\r\n", b"POST /v1/embeddings HTTP/1.1\r\nHost: a\r\nContent-Length: 2\r\n\r\n{}"])
    cuts = [r.randrange(1, len(raw)) for _ in range(2)] if r.random() < 0.3 else ()
    a, c = plain(send(A, raw, cuts)), plain(send(B, raw, cuts))
    return "chat as today", None if a == c else f"{raw}: {a} and {c}"


print(len(MARKS), "markers, the first:", MARKS[:4])
A, B = start(today, 7101, 0), start(new, 7102, int(damage == "model"))
results = refusals()
with concurrent.futures.ThreadPoolExecutor(16) as pool:
    results += list(pool.map(one, range(count))) + list(pool.map(chat, range(count)))
for p in servers:
    p.send_signal(signal.SIGTERM)
for p in servers:
    p.wait(20)
total, wrong = collections.Counter(k for k, _ in results), collections.Counter(k for k, w in results if w)
print("RESULT completions with thinking marks in the text:", len(THOUGHT))
for k in total:
    print(f"RESULT {damage or 'undamaged'}, {k}: {total[k] - wrong[k]} of {total[k]} right")
for k, w in [x for x in results if x[1]][:6 if not damage else 1]:
    print("WRONG", k, w[:1500])
sys.exit(bool(wrong) != bool(damage))
