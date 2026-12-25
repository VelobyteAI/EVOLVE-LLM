"""Asks two workers, today's and one with completions, with a made-up model and made-up texts."""
import atexit, collections, concurrent.futures, hashlib, json, os, random, re, shutil, signal, socket, subprocess, sys, tempfile, time
from array import array
from pathlib import Path
from tokenizers import Tokenizer
sys.path.insert(0, str(Path(__file__).resolve().parent))
import model as made
from model import next_token

today, new, count, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
damage = sys.argv[5] if len(sys.argv) > 5 else ""
root = Path(__file__).resolve().parent.parent
conf = json.loads(Path(os.environ["SERVE_CONFIG"]).read_text())
assets = Path(conf["assets"]).expanduser()
words_of = Tokenizer.from_file(str(assets / "tokenizer.json"))
model = json.loads((root / "models" / (conf["model"] + ".json")).read_text())["model"]
END = json.loads((assets / "generation_config.json").read_text())["eos_token_id"]
END = END[0] if isinstance(END, list) else END
THINK = [words_of.token_to_id(t) for t in ("<think>", "</think>")]
made.END, made.THINK = END, THINK
own = json.loads((assets / "tokenizer_config.json").read_text())
START = own["bos_token"] if own.get("add_bos_token") else None
START = START["content"] if isinstance(START, dict) else START
TURN = "<|im_start|>assistant\n" if words_of.token_to_id("<|im_start|>") is not None else "<｜Assistant｜>"


def tokens_of(prompt):
    ids = words_of.encode(prompt, add_special_tokens=False).ids
    first = [] if START is None or damage == "start" else [words_of.token_to_id(START)]
    return ids if ids[:1] == first else first + ids


good = [i for i in range(1000, 4000) if "\ufffd" not in words_of.decode([i]) and words_of.decode([i])]
good += [i for t in ["한국어", "中文", "é", '"', "\\", "\n", "\t", "</b>", "😀"] for i in words_of.encode(t).ids if "\ufffd" not in words_of.decode([i])] * 40
PART = [i for t in ["한국어의", "中文龘", "é😀🦜"] for i in words_of.encode(t).ids if "\ufffd" in words_of.decode([i])] or [i for i in range(300, 5000) if "\ufffd" in words_of.decode([i])][:40]
made.PART = PART
made.OPENS = [] if conf["model"] == "deepseek" else [151644, 77091, 198]


def call(name, more):
    return "<tool_call>\n" + json.dumps({"name": name, "arguments": more}, ensure_ascii=False) + "\n</tool_call>"


SAID = ["<think>\nIt has to be looked up.\n</think>\n\n" + call("f", {"x": 1}),
        "<think>\nBoth at once.\n</think>\n\nLet me see.\n" + call("f", {"x": "중"}) + "\n" + call("g", {}),
        "<think>\nI could write " + call("f", {"x": 2}) + ", but no.\n</think>\n\nNo tool is needed.",
        "<think>\nSuch as " + call("g", {}) + "?\n</think>\n\n" + call("f", {"y": [1, 2]}),
        "<think>\nNo tool for this one.\n</think>\n\nIt's 21°C.",
        "<think>\nI speak of <tool_call> only.\n</think>\n\n" + call("g", {"z": None}),
        "<think>\nHm.\n" + call("f", {"x": 3}),
        call("f", {"x": 4})]


def told_as(ids):
    return words_of.decode(ids, skip_special_tokens=False)


def unseen(ids):
    """What's left without the thoughts, which end at </think> or before <tool_call>, however the tags are cut into tokens."""
    if not ids or ids[0] != THINK[0]:
        return list(ids)
    for p in range(1, len(ids) + 1):
        text = told_as(ids[:p])
        if "</think>" in text or "<tool_call>" in text:
            if "</think>" in text:
                return ids[p:]
            before = text.index("<tool_call>")
            q = next(q for q in range(p + 1) if len(told_as(ids[:q])) == before)
            return [y for y in ids[q:] if y not in THINK]
    return []


def spelled(text):
    """The same text with the tag of a call in letters, not as its one token."""
    out = []
    for k, part in enumerate(text.split("<tool_call>")):
        for piece in (["<", "tool", "_call", ">"] if k else []) + [part]:
            out += words_of.encode(piece, add_special_tokens=False).ids
    assert made.CALL not in out and told_as(out) == text
    return out


if made.OPENS:
    for text in SAID:
        ids = words_of.encode(text, add_special_tokens=False).ids + [END]
        made.SCRIPTS.append([ids, unseen(ids) or [END]])
    for text in (SAID[0], SAID[6], SAID[6]):
        ids = spelled(text) + [END]
        made.SCRIPTS.append([ids, unseen(ids) or [END]])
servers, THOUGHT = [], []
atexit.register(lambda: [p.send_signal(signal.SIGTERM) or p.wait(20) for p in servers if p.poll() is None])


def start(image, port, bad, thinks=True):
    place = Path(tempfile.mkdtemp()) / "image"
    shutil.copytree(image, place)
    (place / "offline.verdict").chmod(0o755)
    if not thinks:
        facts = array("I", (place / "model.bin").read_bytes())
        assert facts[0] == 12 and list(facts[9:11]) == THINK, list(facts[:13])
        facts[9] = facts[10] = facts[3]
        facts[11] = 0
        (place / "model.bin").chmod(0o644)
        (place / "model.bin").write_bytes(facts.tobytes())
        label = place / "whole.json"
        label.chmod(0o644)
        label.write_text(json.dumps({**json.loads(label.read_text()), "model.bin": hashlib.sha256(facts.tobytes()).hexdigest()}))
    (place / "good").write_text(json.dumps(good))
    config = {"command": ["python3", str(root / "callables/process/serve.py"), str(root / "trial/model.py")], "damaged": bad, "end": END, "think": THINK, "part": PART, "opens": made.OPENS, "scripts": made.SCRIPTS, "good": str(place / "good")}
    (place / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps(config), "trusted"]))
    (place / "conf.json").write_text(json.dumps({**conf, "port": port}))
    p = subprocess.Popen([root / "serve", place, place / "conf.json"], stdout=subprocess.PIPE, stderr=open(place / "err", "w"), text=True)
    servers.append(p)
    if not any(line.startswith("ready") for line in iter(p.stdout.readline, "")):
        sys.exit("did not start: " + (place / "err").read_text()[-800:])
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


def expected(ids, value, most, stop, endless=False):
    whole, said = list(ids), []
    while True:
        y = next_token(whole + said, value, good)
        said.append(y)
        text = words_of.decode([x for x in said if x != END], skip_special_tokens=False)
        ends = [(text.index(x) + len(x), k, text.index(x)) for k, x in enumerate(stop if isinstance(stop, list) else [stop] if stop else []) if x in text]
        if ends:
            return text[: min(ends)[2]], "stop", len(said)
        if y == END and not endless:
            return text, "stop", len(said)
        if len(said) == most:
            return text, "length", len(said)


def one(i):
    r = random.Random(f"completion {seed} {i}")
    prompt = marked(r, 20) if r.random() < 0.5 else words(r, 30) if r.random() < 0.95 else "a" * r.randrange(1, 9)
    prompt = START + prompt if START and r.random() < 0.15 else prompt
    ids = tokens_of(prompt)
    b, value, most, stop, counted = {"prompt": prompt}, "", 16, None, False
    given = r.random() < 0.35
    if given:
        ids = words_of.encode(prompt, add_special_tokens=False).ids[r.choice([0, 0, 1]):] + [r.choice([0, 9, 151642, *THINK, END]) for _ in range(r.randrange(1, 4))]
        if r.random() < 0.15:
            ids = (ids * conf["context"])[: conf["context"] - r.randrange(1, 40)]
            most = min(16, conf["context"] - len(ids))
        b["prompt"] = ("raw", r.choice(["%s", "[%s]", " [ %s ] "]) % ("[" + r.choice([",", ", ", " ,\n"]).join(map(str, ids)) + "]"))
    if r.random() < 0.7:
        most = r.randrange(1, min(60, conf["context"] + 1 - len(ids)))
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
        if r.random() < 0.6:
            stop = r.sample(["a", "e", " t", "in", "é", "the", "th", "zz", "she", "\n", "한국", "21°", "</think>", '"q"', "ther", "wea", "eather"], r.choice([2, 2, 3, 5]))
            if r.random() < 0.1:
                stop.append(stop[0])
        b["stop"] = stop if isinstance(stop, list) or r.random() < 0.5 else [stop]
    if r.random() < 0.5:
        b["model"] = model
    endless = r.random() < 0.3
    if endless or r.random() < 0.2:
        b["ignore_eos"] = endless or r.choice([False, None])
    port = r.choice([B, C])
    if r.random() < 0.15:
        b["response_format"] = r.choice([None, {"type": "text"}])
    elif port == C and not endless and r.random() < 0.3:
        b["response_format"] = r.choice([{"type": "json_object"}, {"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "integer"}}}])
        value += "J"
    for name, v in [("best_of", 1), ("n", 1), ("logprobs", None), ("echo", False), ("suffix", None), ("repetition_penalty", 1.0), ("user", "x"), ("tools", None), ("frequency_penalty", 0), ("top_logprobs", None)]:
        if r.random() < 0.15:
            b[name] = v
    raw = http("/v1/completions", written(r, b))
    cuts = [r.randrange(1, len(raw)) for _ in range(r.randrange(1, 4))] if r.random() < 0.4 else ()
    text, why, said = expected(ids, value, most, stop, endless)
    if damage == "text":
        text += " "
    try:
        got = read(send(port, raw, cuts), counted)
    except Exception as e:
        return ("completion of ids" if given else "completion") + (", several stop texts" if isinstance(stop, list) else ""), f"{type(e).__name__} {e}"[:900] + f" {b}"
    usage = {"prompt_tokens": len(ids), "completion_tokens": said, "total_tokens": len(ids) + said}
    if "<think>" in text or "</think>" in text:
        THOUGHT.append(i)
    want = (text, why, usage if counted or not b.get("stream") else None, model)
    return ("completion of ids" if given else "completion") + (", several stop texts" if isinstance(stop, list) else "") + (", " + ("ended by one" if why == "stop" and text != words_of.decode([], skip_special_tokens=False) else "not ended by one") if isinstance(stop, list) and False else ""), None if got == want else f"{b}: {got} and not {want}"


REFUSED = [
    ("prompt", {"prompt": ["a", "b"]}), ("prompt", {"prompt": ["a"]}), ("prompt", {"prompt": [1, 10**9]}), ("prompt", {"prompt": [[1, 4294967297]]}), ("prompt", {"prompt": [1.0]}), ("prompt", {"prompt": [1, "a"]}), ("prompt", {"prompt": []}), ("prompt", {"prompt": [[]]}), ("prompt", {"prompt": [[1], [2]]}), ("prompt", {"prompt": [[[1]]]}), ("prompt", {"prompt": [-1]}), ("prompt", {"prompt": [True]}), ("prompt", {"prompt": [9] * (conf["context"] + 1)}), ("prompt", {"prompt": [9] * (conf["context"] - 20), "max_tokens": 21}), ("echo", {"prompt": [1, 2], "echo": True}), ("messages", {"prompt": [1, 2], "messages": []}), ("prompt", {"prompt": ""}), ("prompt", {"prompt": None}), ("prompt", {}),
    ("messages", {"prompt": "a", "messages": [{"role": "user", "content": "a"}]}),
    ("tools", {"prompt": "a", "tools": [{"type": "function", "function": {"name": "f"}}]}), ("tool_choice", {"prompt": "a", "tool_choice": "auto"}), ("echo", {"prompt": "a", "echo": True}),
    ("suffix", {"prompt": "a", "suffix": "b"}), ("logprobs", {"prompt": "a", "logprobs": 0}), ("logprobs", {"prompt": "a", "logprobs": 3}), ("best_of", {"prompt": "a", "best_of": 2}), ("n", {"prompt": "a", "n": 2}),
    ("max_completion_tokens", {"prompt": "a", "max_completion_tokens": 3}), ("ignore_eos", {"prompt": "a", "ignore_eos": "yes"}), ("ignore_eos", {"prompt": "a", "ignore_eos": 1}), ("return_token_ids", {"prompt": "a", "return_token_ids": True}),
    ("max_tokens", {"prompt": "a", "max_tokens": 0}), ("max_tokens", {"prompt": "a", "max_tokens": -1}), ("temperature", {"prompt": "a", "temperature": "x"}), ("stream", {"prompt": "a", "stream": "yes"}),
    ("something", {"prompt": "a", "something": 1}), ("stop", {"prompt": "a", "stop": ["a", 3]}), ("stop", {"prompt": "a", "stop": ["a", ""]}), ("stop", {"prompt": "a", "stop": ["a", "b" * 70]}), ("stop", {"prompt": "a", "stop": ["a%d" % k for k in range(33)]}), ("prompt", {"stop": ["a", "b"]}), ("echo", {"prompt": "a", "stop": ["a", "b"], "echo": True}),]
OBJECT, SCHEMA = {"type": "json_object"}, {"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "integer"}}}
THINKING = [("response_format", {"prompt": "a", "response_format": f, **more}) for f in (OBJECT, SCHEMA) for more in ({}, {"stream": True}, {"ignore_eos": True}, {"prompt": "a<think>"})]
UNTHINKING = [("ignore_eos", {"prompt": "a", "response_format": f, "ignore_eos": True}) for f in (OBJECT, SCHEMA)]
UNTHINKING += [("response_format", {"prompt": "a", "response_format": {"type": "json_schema"}}), ("response_format", {"prompt": "a", "response_format": {"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "integer", "multipleOf": 5}}}})]


def refusals():
    out = []
    for port, field, b in [(p, *x) for p in (B, C) for x in REFUSED if START is None or x[1].get("prompt") != ""] + [(B, *x) for x in THINKING] + [(C, *x) for x in UNTHINKING]:
        status, _, body = split(send(port, http("/v1/completions", json.dumps(b))))
        said = json.loads(body)["error"] if status == 400 else body[:200]
        ok = status == 400 and said["param"] == field
        if ok and port == C and field == "prompt" or ok and "response_format" in b:
            print("refused:", json.dumps(b)[:60], "->", said["message"][:140])
        out.append(("refusal", None if ok else f"{b}: {status} {said}"))
    if START:
        for port in (B, C):
            text, why, said = expected(tokens_of(""), "", 16, None)
            got = read(send(port, http("/v1/completions", '{"prompt": ""}')), False)
            want = (text, why, {"prompt_tokens": 1, "completion_tokens": said, "total_tokens": 1 + said}, model)
            out.append(("empty prompt", None if got == want else f"{got} and not {want}"))
    for raw, status in [(http("/v1/completions", '{"prompt": "a"'), 400), (http("/v1/completions", '{"prompt": "a", "model": "other"}'), 404), (http("/v1/completion", '{"prompt": "a"}'), 404), (b"GET /v1/completions HTTP/1.1\r\nHost: a\r\n\r\n", 404),
                        (b"POST /v1/completions HTTP/1.1\r\nHost: a\r\n\r\n", 400), (http("/v1/completions", json.dumps({"prompt": "a b " * (conf["context"] * 3 // 4)})), 400)]:
        got, _, body = split(send(B, raw))
        out.append(("refusal", None if got == status else f"{raw[:80]}: {got} {body[:200]}"))
        if len(raw) > 5000:
            print("too long ->", body[-260:].decode())
    return out


def shape_of(said, ended):
    """How a reply that thinks looks, by its tokens."""
    body = [y for y in said if y != END]
    tags = [y for y in body if y in THINK]
    if body == THINK[:1] or body == THINK[1:]:
        return ("only the opening tag" if body == THINK[:1] else "only the closing tag") + (", ended" if ended else ", cut")
    if body and body[0] == THINK[0] and tags == THINK:
        return "thinking alone" if ended and body[-1] == THINK[1] else "thinking, then an answer" if ended else None
    if body and body[0] == THINK[0] and tags == THINK[:1] and not ended:
        return "cut inside the thoughts"
    if tags == THINK[1:] and ended and body[0] != THINK[1]:
        return "a closing tag in the middle"


ENDINGS = ["", "<think>", "<think>\n", TURN, TURN + "<think>\n", "</think>"]
SHAPES = ["only the opening tag, ended", "only the opening tag, cut", "only the closing tag, ended", "only the closing tag, cut", "thinking alone", "thinking, then an answer", "cut inside the thoughts", "a closing tag in the middle"]


def shapes():
    out = []
    for ending in ENDINGS:
        found, r = {}, random.Random(f"shape {seed} {ending}")
        for i in range(60000):
            if len(found) == len(SHAPES):
                break
            prompt = f"{r.choice(['Paris', 'the weather', '한국어'])} {i}" + ending
            ids = tokens_of(prompt)
            most, said = r.choice([1, 6, 40]), []
            if next_token(ids, "", good) not in THINK and r.random() < 0.9:
                continue
            while len(said) < most and END not in said:
                said.append(next_token(ids + said, "", good))
            found.setdefault(shape_of(said, said[-1] == END), (prompt, ids, most))
            found.pop(None, None)
        for shape in SHAPES:
            if shape not in found:
                out.append((f"shape: {shape}", f"no prompt found with the ending {ending!r}"))
                continue
            prompt, ids, most = found[shape]
            text, why, said = expected(ids, "", most, None)
            if damage == "text":
                text += " "
            for port in (B, C):
                for stream in (False, True):
                    b = {"prompt": prompt, "max_tokens": most, "stream": stream, "stream_options": {"include_usage": True}} if stream else {"prompt": prompt, "max_tokens": most}
                    try:
                        got = read(send(port, http("/v1/completions", json.dumps(b))), stream)
                    except Exception as e:
                        got = f"{type(e).__name__} {e}"[:600]
                    want = (text, why, {"prompt_tokens": len(ids), "completion_tokens": said, "total_tokens": len(ids) + said}, model)
                    out.append((f"shape: {shape}", None if got == want else f"{b}: {got} and not {want}"))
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
    if INSIDE and b.get("include_reasoning") is True:
        b["include_reasoning"] = False
    if r.random() < 0.15:
        b["response_format"] = r.choice([OBJECT, SCHEMA, {"type": "text"}, {"type": "json_schema"}])
    if r.random() < 0.15:
        b["tools"] = [{"type": "function", "function": {"name": "f", "parameters": {"type": "object"}}}]
    if r.random() < 0.05:
        b["ignore_eos"] = True
    raw = http("/v1/chat/completions", written(r, b)) if r.random() < 0.95 else r.choice([b"GET /v1/models HTTP/1.1\r\nHost: a\r\n\r\n", b"GET /health HTTP/1.1\r\n\r\n", b"GET /x HTTP/1.1\r\n\r\n", b"POST /v1/embeddings HTTP/1.1\r\nHost: a\r\nContent-Length: 2\r\n\r\n{}"])
    cuts = [r.randrange(1, len(raw)) for _ in range(2)] if r.random() < 0.3 else ()
    a, c = plain(send(A, raw, cuts)), plain(send(B, raw, cuts))
    return "chat as today", None if a == c else f"{raw}: {a} and {c}"


INSIDE = conf["model"] == "deepseek"
FORM = json.loads((root / "models/families" / "deepseek.json").read_text())["template"]
SWITCH = {} if INSIDE else {"chat_template_kwargs": {"enable_thinking": True}}
SHOW = {"include_reasoning": True} if INSIDE else SWITCH


WORLD = {}


def rendered(messages, tools=None):
    """The prompt as the model's own chat template writes it, with thinking on."""
    if "form" not in WORLD:
        from jinja2.sandbox import ImmutableSandboxedEnvironment
        world = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True)
        world.filters["tojson"] = lambda x: json.dumps(x, ensure_ascii=False)
        WORLD["form"] = world.from_string(own["chat_template"])
    return WORLD["form"].render(messages=messages, tools=tools, add_generation_prompt=True, enable_thinking=True)


def turn_of(text):
    if not INSIDE:
        return words_of.encode(rendered([{"role": "user", "content": text}]), add_special_tokens=False).ids
    return FORM["open"] + FORM["roles"]["user"]["before"] + words_of.encode(text, add_special_tokens=False).ids + FORM["close"]


def parted(text):
    """The model's text as thoughts and answer, None while no closing tag has come. By str.partition, not by our rule."""
    if not INSIDE:
        if not text.startswith("<think>"):
            return "", text
        text = text[7:]
    thought, closed, answer = text.partition("</think>")
    return thought, answer if closed else None


def thinks(ids, value, most, stops):
    """What a client has to get that asked for the thoughts."""
    said = []
    while True:
        y = next_token(ids + said, value, good)
        said.append(y)
        thought, answer = parted(words_of.decode([x for x in said if x != END], skip_special_tokens=False))
        ends = [(answer.index(x) + len(x), i, x) for i, x in enumerate(stops) if x in answer] if answer else []
        if ends:
            return thought, answer[: answer.index(min(ends)[2])], "stop", len(said)
        if y == END or len(said) == most:
            return thought, answer or "", "stop" if y == END else "length", len(said)


def quiet(ids, value, most, stops):
    """What a client has to get whose model thinks, and who doesn't want to see it: by tokens."""
    said, seen, away = [], [], INSIDE
    while True:
        y = next_token(ids + said, value, good)
        said.append(y)
        if y in THINK:
            away = y == THINK[0]
        elif not away and y != END:
            seen.append(y)
        text = words_of.decode(seen, skip_special_tokens=False)
        ends = [(text.index(x) + len(x), i, x) for i, x in enumerate(stops) if x in text]
        if ends:
            return "", text[: text.index(min(ends)[2])], "stop", len(said)
        if y == END or len(said) == most:
            return "", text, "stop" if y == END else "length", len(said)


def told(wire, stream):
    status, head, body = split(wire)
    assert status == 200, (status, body[:300])
    if not stream:
        c = json.loads(body)
        m = c["choices"][0]["message"]
        assert set(m) <= {"role", "content", "reasoning"}, m
        if c["choices"][0]["finish_reason"] == "length" and m.get("reasoning") and not m["content"]:
            assert m["content"] is None, m
        return m.get("reasoning") or "", m["content"] or "", c["choices"][0]["finish_reason"], c["usage"]["completion_tokens"], c["usage"]["prompt_tokens"]
    parts = body.decode().split("\n\n")
    assert parts[-2] == "data: [DONE]", parts[-3:]
    seen = [json.loads(x[6:]) for x in parts[:-2]]
    deltas = [c["choices"][0]["delta"] for c in seen if c["choices"]]
    assert all(set(d) <= {"role", "content", "reasoning"} for d in deltas), deltas
    kinds = [k for d in deltas for k in ("reasoning", "content") if d.get(k)]
    assert kinds == sorted(kinds, reverse=True), "a thought after the answer"
    usage = next(c["usage"] for c in reversed(seen) if c.get("usage"))
    return "".join(d.get("reasoning") or "" for d in deltas), "".join(d.get("content") or "" for d in deltas), next(c["choices"][0]["finish_reason"] for c in reversed(seen) if c["choices"] and c["choices"][0]["finish_reason"]), usage["completion_tokens"], usage["prompt_tokens"]


def show(kind, text, most, stop, value, stream, more=(), unseen=False):
    b = {"messages": [{"role": "user", "content": text}], "max_tokens": most, **SHOW, **dict(more)}
    if unseen:
        b["include_reasoning"] = False
    if stream:
        b["stream"] = True
    if stop:
        b["stop"] = stop
    if value:
        b["temperature"] = ("raw", value)
    ids = turn_of(text)
    formed = "J" if dict(more).get("response_format") in (OBJECT, SCHEMA) else ""
    want = (*(quiet if unseen else thinks)(ids, value + formed, most, [stop] if isinstance(stop, str) else stop or []), len(ids))
    if damage == "text":
        want = (want[0] + " ", *want[1:])
    r = random.Random(f"{kind} {text}")
    raw = http("/v1/chat/completions", written(r, b))
    cuts = [r.randrange(1, len(raw)) for _ in range(2)] if r.random() < 0.3 else ()
    try:
        got = told(send(B, raw, cuts), stream)
    except Exception as e:
        got = f"{type(e).__name__} {e}"[:600]
    return kind, None if got == want else f"{b}: {got} and not {want}"


def hidden(kind, text, most, stop, value, stream, field):
    b = {"messages": [{"role": "user", "content": text}], "max_tokens": most, "stream": stream, **field, **({"stop": stop} if stop else {}), **({"temperature": ("raw", value)} if value else {})}
    raw = http("/v1/chat/completions", written(random.Random(text), b))
    a, c = plain(send(A, raw)), plain(send(B, raw))
    return kind, None if a == c else f"{raw}: {a} and {c}"


TOOLS = [{"type": "function", "function": {"name": n, "description": "말", "parameters": {"type": "object", "properties": {"x": {"type": "integer"}}}}} for n in ("f", "g")]


def thoughts():
    out, found, r = [], collections.defaultdict(list), random.Random(f"thoughts {seed}")
    for i in range(90000):
        if len(found) >= len(SHAPES) and all(len(found[s]) >= 12 for s in SHAPES):
            break
        text = f"{r.choice(['Paris', 'the weather', '한국어'])} {i}"
        ids, most, said = turn_of(text), r.choice([1, 6, 40]), []
        if next_token(ids, "", good) not in THINK and r.random() < 0.9:
            continue
        while len(said) < most and END not in said:
            said.append(next_token(ids + said, "", good))
        shape = shape_of(said, said[-1] == END)
        if shape and len(found[shape]) < 12:
            found[shape].append((text, most))
    for shape in SHAPES:
        if len(found[shape]) < 12:
            out.append((f"thoughts shown, {shape}", f"only {len(found[shape])} found"))
        for text, most in found[shape]:
            for stream in (False, True):
                out.append(show(f"thoughts shown, {shape}", text, most, None, "", stream))
                pair = [send(B, http("/v1/chat/completions", json.dumps({"messages": [{"role": "user", "content": text}], "max_tokens": most, "stream": stream, **x}))) for x in ({**SWITCH, "include_reasoning": False}, {**SHOW, "include_reasoning": True})]
                without, with_them = told(pair[0], stream), told(pair[1], stream)
                out.append(("side by side, the same but for the thoughts", None if without[0] == "" and without[1:] == with_them[1:] or not INSIDE and next_token(turn_of(text), "", good) != THINK[0] else f"{text}: {without} and {with_them}"))
                thought, answer, *_ = thinks(turn_of(text), "", most, [])
                both = [x for x in sorted({answer[i : i + n] for n in (1, 2, 3) for i in range(len(answer) - n + 1)}) if x in thought and x.strip()]
                if both:
                    out.append(show("a stop text in the thoughts and in the answer", text, most, r.choice(both), "", stream))
                out.append(hidden(f"thoughts hidden, {shape}", text, most, None, "", stream, r.choice([{}, {"include_reasoning": False}, {"include_reasoning": None}] + ([] if INSIDE else [{"chat_template_kwargs": {"enable_thinking": False}}, {"include_reasoning": True}]))))
    for b, field in ([] if INSIDE else [({"response_format": OBJECT, "include_reasoning": False}, "response_format"), ({"chat_template_kwargs": {"enable_thinking": True, "x": 1}}, "chat_template_kwargs"), ({"chat_template_kwargs": {"enable_thinking": "yes"}}, "chat_template_kwargs")]) + [*([] if INSIDE else [({"response_format": OBJECT}, "response_format"), ({"response_format": SCHEMA}, "response_format"), ({"response_format": OBJECT, "stop": ["a", "b"]}, "response_format")]),
                     *([({"tools": [{"type": "function", "function": {"name": "f"}}]}, None)] if INSIDE else [({"tools": TOOLS, "response_format": OBJECT}, "response_format")]), ({"chat_template_kwargs": {"enable_thinking": True, "y": 2}}, "chat_template_kwargs"), ({"stop": 3}, "stop"), ({"echo": True}, None if INSIDE else "echo")]:
        for stream in ({}, {"stream": True}):
            raw = http("/v1/chat/completions", json.dumps({"messages": [{"role": "user", "content": "a"}], **SHOW, **b, **stream}))
            status, _, body = split(send(B, raw))
            said = json.loads(body)["error"] if status == 400 else {"param": body[:200]}
            if status == 400 and not stream:
                print("RESULT refused beside thoughts:", field, "->", said["message"][:150])
            right = status == 400 and (said["param"] == field if field else plain(send(A, raw)) == plain(send(B, raw)))
            out.append(("thoughts, refused", None if right else f"{b}: {status} {said}"))
    for f in (OBJECT, SCHEMA):
        for stream in (False, True):
            for more in ({}, {"include_reasoning": None}, {"include_reasoning": False}, {"include_reasoning": True}):
                raw = http("/v1/chat/completions", json.dumps({"messages": [{"role": "user", "content": "a"}], "tools": TOOLS, "response_format": f, "stream": stream, **more}))
                a, b = split(send(A, raw)), split(send(B, raw))
                fields = [json.loads(x[2])["error"]["param"] if x[0] == 400 else x[2][:200] for x in (a, b)]
                if not stream and f is OBJECT:
                    print("RESULT tools beside a schema, without the switch:", more, a[0], fields[0], "|", b[0], fields[1], "|", json.loads(b[2])["error"]["message"][:120] if b[0] == 400 else "")
                out.append(("tools beside a schema, without the switch, refused as today", None if a[0] == b[0] == 400 and a[2] == b[2] and (INSIDE or fields[1] == "response_format") else f"{more} {f} {stream}: {a} and {b}"))
    if not INSIDE:
        for stream in (False, True):
            wire = send(B, http("/v1/chat/completions", json.dumps({"messages": [{"role": "user", "content": "a"}], **SWITCH, "include_reasoning": False, "stream": stream, "tools": [{"type": "function", "function": {"name": "f"}}]})))
            out.append(("tools beside thoughts that stay hidden, answered", None if split(wire)[0] == 200 and b"<think>" not in wire and b'"reasoning"' not in wire else str(wire)))
    for value in ({"type": "text"}, None):
        out.append(show("thoughts shown, with a format of text", "Paris 3", 40, None, "", True, {"response_format": value}.items()))
    return out




def called(wire, stream, shown=False):
    status, head, body = split(wire)
    assert status == 200, (status, body[:300])
    if not stream:
        c = json.loads(body)
        m = c["choices"][0]["message"]
        assert shown or "reasoning" not in m, m
        return m["content"] or "", [(x["function"]["name"], x["function"]["arguments"]) for x in m.get("tool_calls") or []], c["choices"][0]["finish_reason"], c["usage"]["completion_tokens"], c["usage"]["prompt_tokens"], m.get("reasoning") or ""
    seen = [json.loads(x[6:]) for x in body.decode().split("\n\n")[:-2]]
    text, calls, thought = "", {}, ""
    for d in (c["choices"][0]["delta"] for c in seen if c["choices"]):
        assert shown or "reasoning" not in d, d
        thought += d.get("reasoning") or ""
        text += d.get("content") or ""
        for x in d.get("tool_calls") or []:
            name, args = calls.get(x["index"], ("", ""))
            calls[x["index"]] = name + (x["function"].get("name") or ""), args + (x["function"].get("arguments") or "")
    usage = next(c["usage"] for c in reversed(seen) if c.get("usage"))
    return text, [calls[k] for k in sorted(calls)], next(c["choices"][0]["finish_reason"] for c in reversed(seen) if c["choices"] and c["choices"][0]["finish_reason"]), usage["completion_tokens"], usage["prompt_tokens"], thought


def thinking_calls(i):
    """Tools beside thoughts, shown and hidden: the thoughts, and the reply of a model that says only the rest."""
    r = random.Random(f"calling {seed} {i}")
    messages, stream = [{"role": "user", "content": words(r, 12) + str(i)}], r.random() < 0.5
    strict = r.random() < 0.4
    tools = [{**t, "function": {**t["function"], "strict": True}} for t in TOOLS] if strict else TOOLS
    ids = words_of.encode(rendered(messages, tools), add_special_tokens=False).ids
    said = []
    while END not in said:
        said.append(next_token(ids + said, "", good))
    most = r.choice([200, 200, r.randrange(1, len(said) + 1)])
    part = said[:most]
    left = len(unseen(part))
    show = r.choice([{}, {"include_reasoning": True}, {"include_reasoning": False}])
    within = re.search("<(tool?|tool_?c?a?l?l?|to?)?$", told_as(part)) is not None and part[-1] != END
    never = told_as(said).startswith("<think>") and "</think>" not in told_as(said)
    kind = ("cut off within the tag, " if within else "a call in thoughts never closed, " if never else "") + ("hidden, " if show.get("include_reasoning") is False else "shown, ") + ("streamed, " if stream else "whole, ") + ("tools beside hidden thoughts, " if show.get("include_reasoning") is False else "tools beside shown thoughts, ") + ("to the end" if len(part) == len(said) else "cut off")
    b = {"messages": messages, "tools": tools, "stream": stream}
    stop = r.choice([None, None, None, ["needed", "zz"], "21"])
    if stop:
        b["stop"] = stop
    try:
        got = called(send(B, http("/v1/chat/completions", json.dumps({**b, **SWITCH, **show, "max_tokens": most}))), stream, True)
        thought, got = got[-1], got[:-1]
        text = words_of.decode(part, skip_special_tokens=False)
        meant = re.split("</think>|<tool_call>", text[7:])[0].replace("<|im_end|>", "") if text.startswith("<think>") and show.get("include_reasoning") is not False else ""
        assert thought == meant, ("the thoughts", thought, meant)
        if left and part[-1] != END or END in unseen(part):
            other = called(send(B, http("/v1/chat/completions", json.dumps({**b, "max_tokens": 200 if END in part else left}))), stream)[:-1]
            want = (*other[:3], got[3] if stop else len(part), len(ids))
        else:
            want = ("", [], "stop" if part[-1] == END else "length", len(part), len(ids))
    except Exception as e:
        return kind, f"{type(e).__name__} {e}"[:500] + f" {words_of.decode(said, skip_special_tokens=False)!r}"
    if strict and any(json.loads(a).get("x") == "중" for _, a in got[1] if a.endswith("}")):
        STRICT.append(got)
        kind = "a strict tool, called against its schema, " + kind.split(",")[-2].strip()
    TOLD.append((words_of.decode(part, skip_special_tokens=False), (thought[:40], *got)))
    return kind, None if got == want else f"{words_of.decode(part, skip_special_tokens=False)!r} {b.get('stop')}: {got} and not {want}"


def calling(i):
    """Tools beside the switch are refused by name, also a call that must be made; without the switch all is as today."""
    r = random.Random(f"calling {seed} {i}")
    how = r.choice([{}, {"tool_choice": "auto"}, {"tool_choice": "none"}, {"tool_choice": "required"}, {"tool_choice": {"type": "function", "function": {"name": "f"}}}, {"parallel_tool_calls": False}, {"tool_choice": "required", "parallel_tool_calls": False}])
    b = {"messages": [{"role": "user", "content": words(r, 12) + str(i)}], "stream": r.random() < 0.5, "max_tokens": r.randrange(1, 60), **r.choice([{}, {"stop": ["needed", "zz"]}])}
    with_tools = {**b, "tools": TOOLS, **how}
    think = {**SWITCH, **r.choice([{}, {"include_reasoning": True}, {"include_reasoning": False}, {"include_reasoning": None}])}
    ask = lambda port, x: send(port, http("/v1/chat/completions", json.dumps(x)))
    name = json.dumps(how.get("tool_choice", "one at a time" if how else "no choice")).strip('"')[:12]
    before, after = plain(ask(A, with_tools)), plain(ask(B, with_tools))
    forced = how not in ({}, {"tool_choice": "auto"}, {"tool_choice": "none"})
    if before != after or (b" 400 " if forced else b" 200 ") not in after[:20]:
        return f"tools without thinking, as today, {name}", f"{with_tools}: {before} and {after}"
    got = ask(B, {**with_tools, **think})
    if how.get("tool_choice") == "none":
        want = ask(B, {**b, **think})
        return "tools with none beside thinking, as without tools", None if plain(got) == plain(want) else f"{with_tools} {think}: {got} and not {want}"
    if how in ({}, {"tool_choice": "auto"}):
        return "tools beside thinking, answered", None if b" 200 " in got[:20] else f"{got}"
    status, _, body = split(got)
    return f"tools beside thinking, refused, {name}", None if status == 400 and json.loads(body)["error"]["param"] == ("tool_choice" if "tool_choice" in how else "parallel_tool_calls") else f"{with_tools} {think}: {got}"


TOLD, STRICT = [], []


PIECES = ['a"', "\\\\", "\\", '"', "]}", "[{", '{"type":"text"}', "\n", "", "한국어", "😀", "\t", "]", ",", "},{", "x"]


def parts(i):
    """A message's text parts: the reply is the one to the same message written as one text, joined with a line break."""
    r = random.Random(f"parts {seed} {i}")
    lone, one, split_up = [], [], False
    talk = [("system", 0.3), ("user", 1), ("assistant", 0.3)]
    said = [role for role, p in talk if r.random() < p]
    if said[-1] == "assistant":
        said.append("user")
    for role in said:
        texts = ["".join(r.choice(PIECES + W) for _ in range(r.randrange(0, 5))) for _ in range(r.choice([1, 2, 2, 3, 5]))]
        texts[0] += "a"
        more = lambda: r.choice([{}, {}, {"cache_control": None}])
        whole = r.random() < 0.2
        lone.append({"role": role, "content": "\n".join(texts) if whole else [{"type": "text", "text": t, **more()} if r.random() < 0.7 else {"text": t, "type": "text"} for t in texts]})
        one.append({"role": role, "content": "\n".join(texts)})
        split_up |= not whole and len(texts) > 1
    b = {"max_tokens": r.randrange(1, 30), "stream": r.random() < 0.5}
    if r.random() < 0.3:
        b["stop"] = r.choice(["a", ["in", "e"]])
    if r.random() < 0.3:
        b.update(SHOW)
    if r.random() < 0.1:
        b["response_format"] = {"type": "text"}
    ascii = r.random() < 0.5
    space = r.choice([(",", ":"), (", ", ": "), (" ,\n", " :\t")])
    show = lambda m: http("/v1/chat/completions", json.dumps(dict(r.sample(list({"messages": m, **b}.items()), len(b) + 1)), ensure_ascii=ascii, separators=space))
    raw = show(lone)
    got, want = plain(send(B, raw)), plain(send(B, show(one)))
    if damage == "text":
        want += b" "
    if INSIDE is False and not split_up and SHOW.keys() - b.keys() and got != plain(send(A, raw)):
        return "parts, only one each, as today", f"{raw}"
    if split_up and SHOW.keys() - b.keys():
        before = plain(send(A, raw))
        ALIKE.append("the same as today" if got == before else "refused today, served now" if b" 400 " in before[:20] and b" 200 " in got[:20] else "another reply than today")
    return "text parts, joined with a line break", None if got == want else f"{raw}: {got} and not {want}"


def with_tools(i):
    r = random.Random(f"parts and tools {seed} {i}")
    b = {"messages": [{"role": "user", "content": [{"type": "text", "text": words(r, 5) + "a"} for _ in range(2)]}], "tools": TOOLS, "max_tokens": 40, "stream": r.random() < 0.5}
    raw = http("/v1/chat/completions", json.dumps(b))
    a, c = plain(send(A, raw)), plain(send(B, raw))
    return "text parts beside tools, as today", None if a == c else f"{raw}: {a} and {c}"


def broken():
    out = []
    for name, content in [("a picture among them", [{"type": "text", "text": "a"}, {"type": "image_url", "image_url": {"url": "x"}}]), ("a part without a kind", [{"text": "a"}, {"text": "b"}]), ("a number", [{"type": "text", "text": 1}, {"type": "text", "text": "b"}]), ("a list in a list", [[{"type": "text", "text": "a"}], {"type": "text", "text": "b"}]), ("no parts", [])]:
        raw = http("/v1/chat/completions", json.dumps({"messages": [{"role": "user", "content": content}]}))
        a, c = plain(send(A, raw)), plain(send(B, raw))
        out.append(("odd parts, as today", None if a == c and (split(send(B, raw))[0] == 400 or not content) else f"{name}: {a} and {c}"))
    lone = [{"type": "text", "text": "a" * 3}, {"type": "text", "text": "b"}]
    for size in (65536, 65535):
        body = json.dumps({"messages": [{"role": "user", "content": lone}], "max_tokens": 5})
        body = body[:-1] + " " * (size - len(body)) + "}"
        got = split(send(B, http("/v1/chat/completions", body)))
        want = split(send(B if size <= 65536 else A, http("/v1/chat/completions", json.dumps({"messages": [{"role": "user", "content": "aaa\nb"}], "max_tokens": 5}) if size <= 65536 else body)))
        same = got[0] == want[0] and re.sub(rb'"created":\d+|"id":"[^"]*"', b"", got[2]) == re.sub(rb'"created":\d+|"id":"[^"]*"', b"", want[2])
        out.append(("parts at the size limit", None if same else f"{size}: {got[0]} {got[2][:200]} and not {want[0]} {want[2][:200]}"))
    return out


ALIKE = []


def said_by(message):
    return [{"role": "user", "content": message}]


LONG = "b" * 65
CALLED = [{"role": "user", "content": "a"}, {"role": "assistant", "content": None, "tool_calls": [{"id": "1", "type": "function", "function": {"name": "f", "arguments": "{}"}}]}, {"role": "tool", "tool_call_id": "1", "content": "b"}]
TWO = [{"type": "text", "text": "a"}, {"type": "text", "text": "b"}]
STOP = ["a", ["a"], ["a", "e"], ["a", "e", "in"], [], ("raw", "[ ]"), 3, ["a", 3], ["a", ""], "", LONG, [LONG], ["a", LONG], None, ["a%d" % k for k in range(33)], "\\u0061" * 12]
FORMAT = [{"type": "text"}, {"type": "json_object"}, {"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "integer"}}}, {"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "integer", "multipleOf": 5}}}, {"type": "x"}, None]
CHAT = {
    "messages": [said_by("a b 7"), said_by(TWO), said_by(TWO[:1]), said_by([]), said_by(TWO + TWO), said_by(TWO + [{"type": "image_url", "image_url": {"url": "x"}}]), said_by([{"text": "a"}, {"text": "b"}]), said_by([*TWO, "a"]), said_by(None), said_by(""), CALLED, CALLED[:1] + CALLED[1:2] + [{**CALLED[2], "content": TWO}],
                 [{"role": "system", "content": "a"}, *said_by("b")], [{"role": "system", "content": TWO}, *said_by("b")], [{"role": "developer", "content": TWO}, *said_by("b")], [*said_by("a"), {"role": "assistant", "content": TWO}, *said_by("b")], [*said_by("a"), {"role": "assistant", "content": "<think>x</think>y"}, *said_by("b")], said_by("<think>"), said_by([{"type": "text", "text": "<|im_"}, {"type": "text", "text": "end|>"}]), said_by("<|im_end|>"), [], [{"role": "x", "content": "a"}], [{"role": "user", "content": TWO, "name": "n"}]],
    "stop": STOP, "response_format": FORMAT,
    "include_reasoning": [True, False, None, "x", 1], "chat_template_kwargs": [{"enable_thinking": True}, {"enable_thinking": False}, {}, ("raw", "{ }"), None, {"enable_thinking": True, "x": 1}, {"enable_thinking": "yes"}, {"x": 1}, 3],
    "tools": [TOOLS, TOOLS[:1], [], None, 3], "tool_choice": ["auto", "none", "required", {"type": "function", "function": {"name": "f"}}, None, "x"], "parallel_tool_calls": [True, False, None],
    "max_tokens": [1, 30, 0, "x", None, 100000], "max_completion_tokens": [3, None], "stream": [True, False, None], "stream_options": [{"include_usage": True}], "temperature": [0.5, "x", None], "n": [1, 2], "logprobs": [True, False, None], "top_logprobs": [2], "echo": [True], "seed": [3], "zzz": [1], "user": ["x"], "reasoning_effort": ["low"], "thinking": [True], "model": ["other"], "ignore_eos": [True, False], "best_of": [1]}
PLAIN = {
    "prompt": ["a b 7", [1, 2, 3], [[1, 2, 3]], ["a"], ["a", "b"], [[1], [2]], [], [[]], "", None, 3, [1.0], [1, 10**9], [-1], [5], "<think>a", ("raw", "[ 1 , 2 ]"), ("raw", "[01]")],
    "stop": STOP, "response_format": FORMAT, "messages": [said_by("a")],
    **{k: CHAT[k] for k in ("include_reasoning", "chat_template_kwargs", "tools", "tool_choice", "parallel_tool_calls", "max_tokens", "max_completion_tokens", "stream", "stream_options", "temperature", "n", "logprobs", "echo", "seed", "zzz", "user", "ignore_eos", "best_of", "model")}}


def compared(path, base, given):
    body = {**base, **given}
    show = lambda v: v[1] if isinstance(v, tuple) else json.dumps(v)
    raw = http(path, "{" + ", ".join(f"{json.dumps(k)}: {show(v)}" for k, v in body.items()) + "}")
    a, b = plain(send(A, raw)), plain(send(B, raw))
    if a == b:
        return None, a, b
    x, y = int(a.split()[1]), int(b.split()[1])
    return ("1 refused today, served then" if x != 200 and y == 200 else "2 served today, another reply then" if x == y == 200 else "3 served today, REFUSED then" if x == 200 else "4 refused in other words"), a, b


def changes(i):
    """A request of anything at all, asked at both workers; if the answers differ, it's made as small as it can be while they differ in the same way."""
    r = random.Random(f"changes {seed} {i}")
    path, every, base = ("/v1/completions", PLAIN, {"prompt": "a b 7", "max_tokens": 6}) if r.random() < 0.35 else ("/v1/chat/completions", CHAT, {"messages": said_by("a b 7"), "max_tokens": 6})
    names = r.sample(list(every), r.choice([1, 1, 2, 2, 3, 4, 6]))
    given = {k: r.choice(every[k]) for k in names}
    kind, a, b = compared(path, base, given)
    if kind is None:
        return None
    again = True
    while again:
        again = False
        for k in list(given):
            less = {x: v for x, v in given.items() if x != k}
            other = compared(path, base, less)
            if other[0] == kind:
                given, a, b, again = less, *other[1:], True
                break
    show = lambda v: v[1] if isinstance(v, tuple) else json.dumps(v, ensure_ascii=False)
    return kind, path, " + ".join(f"{k}={show(v)[:150]}" for k, v in sorted(given.items())), a.split(b"\n\n", 1)[-1][-330:], b.split(b"\n\n", 1)[-1][-330:]


def thinking(i):
    r = random.Random(f"thinking {seed} {i}")
    text = words(r, 20) + "a"
    most, value, stream = r.randrange(1, 60), r.choice(["", "", "0", "0.5", "0.25", "0.25"]), r.random() < 0.5
    stop = r.choice([None, None, "a", "e", ["in"], ["a", "e"], ["in", " t", "é"], "</think>", "think", ["\n", "<"]])
    if INSIDE and r.random() < 0.3:
        f = r.choice([OBJECT, SCHEMA])
        b = http("/v1/chat/completions", json.dumps({"messages": [{"role": "user", "content": text}], "max_tokens": most, "response_format": f, **SHOW}))
        a = split(send(A, b))
        return ("thoughts beside a format, refused today" if a[0] != 200 else "thoughts beside a format"), show("", text, most, stop, value, stream, {"response_format": f}.items())[1]
    if r.random() < 0.75:
        return show("thoughts shown" + (", with letters cut in two" if value == "0.25" else ""), text, most, stop, value, stream)
    if not INSIDE and r.random() < 0.5:
        return show("thinking, not shown", text, most, stop, value, stream, unseen=True)
    return hidden("thoughts hidden", text, most, stop, value, stream, r.choice([{}, {"include_reasoning": False}] + ([] if INSIDE else [{"chat_template_kwargs": {"enable_thinking": False}}])))


print("RESULT", model, "end", END, "thoughts", THINK, "start", START, "turn", repr(TURN))
print("RESULT tokens that are part of a letter:", len(PART))
print("RESULT Hugging Face puts before a text:", words_of.encode("a").tokens[:-1])
A, B, C = start(today, 7101, 0), start(new, 7102, int(damage == "model")), start(new, 7103, int(damage == "model"), False)
if os.environ.get("SPECIAL"):
    said = [split(send(p, http("/v1/chat/completions", json.dumps({"messages": [{"role": "user", "content": "a"}], **SWITCH})))) for p in (A, B)]
    right = said[1][0] == 400 and json.loads(said[1][2])["error"]["param"] == "chat_template_kwargs" and said[0][2] == said[1][2]
    print("RESULT with special tags, the switch:", said[1][2][:200].decode(), "RIGHT" if right else "WRONG")
    sys.exit(not right)
results = refusals() + shapes() + thoughts() + broken()
with concurrent.futures.ThreadPoolExecutor(16) as pool:
    results += list(pool.map(one, range(count))) + list(pool.map(chat, range(count))) + list(pool.map(thinking, range(2 * count))) + list(pool.map(parts, range(count))) + list(pool.map(with_tools, range(count // 10))) + ([] if INSIDE else list(pool.map(calling, range(count // 3))) + list(pool.map(thinking_calls, range(count))))
if not damage and count > 1000:
    with concurrent.futures.ThreadPoolExecutor(16) as pool:
        found = list(pool.map(changes, range(20000)))
    seen = collections.Counter(x[:3] for x in found if x)
    print("RESULT random requests at both workers:", len(found), "asked,", sum(x is None for x in found), "the same,", sum(seen.values()), "changed,", len(seen), "smallest forms")
    for key in sorted(seen):
        x = next(x for x in found if x and x[:3] == key)
        print("CHANGE", seen[key], "|", " | ".join(key), "| TODAY", x[3], "| THEN", x[4])
    results.append(("nobody served today is refused then", "; ".join(" | ".join(k) for k in seen if k[0].startswith("3")) or None))
for p in servers:
    p.send_signal(signal.SIGTERM)
for p in servers:
    p.wait(20)
total, wrong = collections.Counter(k for k, _ in results), collections.Counter(k for k, w in results if w)
print("RESULT messages in several parts, against today:", {k: ALIKE.count(k) for k in sorted(set(ALIKE))})
print("RESULT completions with thinking marks in the text:", len(THOUGHT))
print("RESULT strict tools called against their schema:", len(STRICT), STRICT[:1])
for text, got in {t: g for t, g in TOLD if t.endswith("<|im_end|>")}.items():
    print("RESULT hidden thoughts and tools:", repr(text[:150]), "->", got[:3])
for k in total:
    print(f"RESULT {damage or 'undamaged'}, {k}: {total[k] - wrong[k]} of {total[k]} right")
shown_of = collections.Counter()
for k, w in [x for x in results if x[1] and (shown_of.update([x[0]]) or shown_of[x[0]] <= 4)][:14 if not damage else 1]:
    print("WRONG", k, w[:1500])
sys.exit(bool(wrong) != bool(damage))
