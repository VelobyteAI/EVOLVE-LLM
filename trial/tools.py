"""Asks two workers, one that knows no tools and one that does, with a made-up model."""
import collections, concurrent.futures, json, os, random, re, shutil, signal, socket, subprocess, sys, tempfile, time
from pathlib import Path
import jinja2, jinja2.sandbox
from tokenizers import Tokenizer

today, new, count, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
damage = sys.argv[5] if len(sys.argv) > 5 else ""
root = Path(__file__).resolve().parent.parent
conf = json.loads(Path(os.environ["SERVE_CONFIG"]).read_text())
assets = Path(conf["assets"]).expanduser()
words_of = Tokenizer.from_file(str(assets / "tokenizer.json"))
env = jinja2.sandbox.ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True)
env.filters["tojson"] = lambda x, **_: json.dumps(x, ensure_ascii=False)


def refuse(why):
    raise ValueError(why)


env.globals["raise_exception"] = refuse
template = env.from_string(json.loads((assets / "tokenizer_config.json").read_text())["chat_template"])
servers = []


def start(image, port, bad):
    place = Path(tempfile.mkdtemp()) / "image"
    shutil.copytree(image, place)
    (place / "offline.verdict").chmod(0o755)
    config = {"command": ["python3", str(root / "callables/process/serve.py"), str(root / "trial/model.py")], "damaged": bad, "draw": 16, "log": str(place / "prompts")}
    (place / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps(config), "trusted"]))
    (place / "conf.json").write_text(json.dumps({**conf, "port": port}))
    p = subprocess.Popen([root / "serve", place, place / "conf.json"], stdout=subprocess.PIPE, stderr=open(place / "err", "w"), text=True)
    line = p.stdout.readline()
    while line and not line.startswith("ready"):
        line = p.stdout.readline()
    if not line:
        sys.exit("did not start: " + (place / "err").read_text()[-800:])
    servers.append(p)
    return port, place


def send(port, raw, cut=None):
    with socket.create_connection(("127.0.0.1", port), timeout=120) as s:
        for part in ([raw] if cut is None else [raw[:cut], raw[cut:]]):
            s.sendall(part)
            if cut is not None:
                time.sleep(0.002)
        out = b""
        while got := s.recv(65536):
            out += got
        return out


class Raw(str):
    pass


def http(body):
    body = body.encode()
    return b"POST /v1/chat/completions HTTP/1.1\r\nHost: a\r\nContent-Length: %d\r\n\r\n" % len(body) + body


def show(v, ascii=False):
    if isinstance(v, Raw):
        return str(v)
    if isinstance(v, dict):
        return "{" + ",".join(json.dumps(k) + ":" + show(x, ascii) for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ",".join(show(x, ascii) for x in v) + "]"
    return json.dumps(v, ensure_ascii=ascii)


def written(r, d):
    items = list(d.items())
    r.shuffle(items)
    ascii = r.random() < 0.5
    return "{" + r.choice([",", ", ", " ,\n"]).join(show(k) + r.choice([":", ": "]) + show(v, ascii) for k, v in items) + "}"


def plain(wire):
    head, _, body = wire.partition(b"\r\n\r\n")
    size = re.search(rb"Content-Length: (\d+)", head)
    if size and int(size[1]) != len(body):
        return b"WRONG LENGTH " + wire
    body = re.sub(rb'"id":"[^"]*"', b'"id":""', body)
    return re.sub(rb"Content-Length: \d+", b"", head) + b"\n" + re.sub(rb'"created":\d+', b'"created":0', body)


def read(wire):
    """Status, content, calls, finish_reason, usage and the IDs of the calls."""
    head, _, body = wire.partition(b"\r\n\r\n")
    status = int(head.split()[1])
    if status != 200:
        return status, plain(wire).decode(errors="replace")
    if b"text/event-stream" not in head:
        c = json.loads(body)
        m, f = c["choices"][0]["message"], c["choices"][0]["finish_reason"]
        calls = m.get("tool_calls") or []
        assert all(x["type"] == "function" for x in calls)
        return status, m.get("content") or "", [(x["function"]["name"], x["function"]["arguments"]) for x in calls], f, [x["id"] for x in calls]
    if b"chunked" in head.lower():
        whole, rest = b"", body
        while rest:
            size, _, rest = rest.partition(b"\r\n")
            whole, rest = whole + rest[: int(size, 16)], rest[int(size, 16) + 2 :]
        body = whole
    lines = [l[6:] for l in body.split(b"\n") if l.startswith(b"data: ")]
    assert lines[-1].strip() == b"[DONE]", lines[-1]
    content, calls, why, ids = "", {}, None, []
    for line in lines[:-1]:
        c = json.loads(line)
        if not c["choices"]:
            continue
        d = c["choices"][0]["delta"]
        content += d.get("content") or ""
        for x in d.get("tool_calls") or []:
            if x["index"] not in calls:
                assert x["type"] == "function" and x["index"] == len(calls)
                calls[x["index"]] = [x["function"]["name"], ""]
                ids.append(x["id"])
            calls[x["index"]][1] += x["function"].get("arguments") or ""
        why = c["choices"][0]["finish_reason"] or why
    return status, content, [tuple(x) for x in calls.values()], why, ids


W = ["the", "weather", " is", "\n", "Paris", "21°C", "한국어", "中文", "\U0001f600", '"q"', "\\n", "{", "}", "x+1;", "é", "  ", "12345", "<tag>", "\t", "</b>", "<"]


def words(r, most):
    return "".join(r.choice(W) + r.choice(["", " "]) for _ in range(r.randrange(1, most)))


def value(r, deep):
    k = r.randrange(9 if deep else 6)
    if k < 2:
        return words(r, 4)
    if k < 6:
        return r.choice([1, 0, -7, 1.5, 12345, True, False, None, "", "}", "</tool_call>", '{"a"', "\\", "é"])
    if k == 6:
        return [value(r, deep - 1) for _ in range(r.randrange(4))]
    return {r.choice(["a", "b", "city", "ключ", "x y"]) + str(n): value(r, deep - 1) for n in range(r.randrange(4))}


def an_object(r):
    return {r.choice(["city", "unit", "n", "é", "deep"]) + str(n): value(r, 2) for n in range(r.randrange(4))}


def spaced(r, v):
    return json.dumps(v, ensure_ascii=r.random() < 0.5, separators=r.choice([(", ", ": "), (",", ":"), (" , ", " :")]), indent=r.choice([None, None, 1]))


def safe(text):
    return re.sub(r"</?(tool_call|tool_response|think)>|<\|\w+\|>", "", text)


NAMES = ["f", "get_weather", "a-b", "X1", "n" * 64]


def some_tools(r):
    out = []
    for name in r.sample(NAMES, r.randrange(1, 4)):
        f = {"name": name}
        if r.random() < 0.8:
            f["description"] = safe(words(r, 8))
        if r.random() < 0.8:
            f["parameters"] = {"type": "object", "properties": {"city": {"type": "string", "enum": ["a", "b"]}, "n": {"type": "number", "minimum": r.choice([0, 1.5, -3])}}, "required": ["city"]}
        if r.random() < 0.2:
            f["strict"] = r.random() < 0.5
        t = {"type": "function", "function": f}
        out.append(dict(reversed(t.items())) if r.random() < 0.3 else t)
    return out


def text_in(r, text):
    """The text as a client may write it: whole, or in parts that a line break joins."""
    if "\n" in text and r.random() < 0.6 or r.random() < 0.1:
        return [{"type": "text", "text": x} for x in text.split("\n")]
    return text


def talk_of(r, i, tools):
    """Messages as a client sends them, and as Hugging Face's template takes them."""
    sent, taken = [], []

    def add(m, t=None):
        sent.append(m)
        taken.append(t or m)

    if r.random() < 0.4:
        t = safe(words(r, 8))
        add({"role": r.choice(["system", "developer"]), "content": text_in(r, t)}, {"role": "system", "content": t})
    for _ in range(r.randrange(4)):
        t = safe(words(r, 12))
        add({"role": "user", "content": text_in(r, t)}, {"role": "user", "content": t})
        k = r.randrange(4)
        t = "" if k == 1 else safe(words(r, 12))
        m = {"role": "assistant", "content": None if k == 1 else text_in(r, t)}
        want = {"role": "assistant", "content": t}
        if k and r.random() < 0.4:
            m[r.choice(["reasoning", "reasoning_content"])] = want["reasoning_content"] = safe(words(r, 8))
        if k:
            m["tool_calls"], want["tool_calls"] = [], []
            for n in range(r.randrange(1, 4)):
                good = r.random() < 0.85
                a = spaced(r, json.loads(safe(json.dumps(an_object(r), ensure_ascii=False)))) if good else r.choice(["", '{"x": 1', "[1]", "null", '{"x":1} {'])
                name = r.choice(NAMES)
                m["tool_calls"].append({"id": f"c{n}", "type": "function", "function": {"name": name, "arguments": a}})
                want["tool_calls"].append({"function": {"name": name, "arguments": a if good else "{}"}})
        add(m, want)
        if k:
            for n in range(len(m["tool_calls"])):
                t = safe(words(r, 8))
                add({"role": "tool", "tool_call_id": f"c{n}", "content": text_in(r, t)}, {"role": "tool", "content": t})
    if not taken or taken[-1]["role"] != "tool" or r.random() < 0.5:
        t = f"{i} " + safe(words(r, 15))
        add({"role": "user", "content": text_in(r, t)}, {"role": "user", "content": t})
    if damage == "prompt":
        for m in taken:
            m["content"] = m["content"].replace("\n", "")
    return sent, taken


def ids_of(text):
    return words_of.encode(text, add_special_tokens=False).ids


def rule_of(kind, once, names):
    tags = [{"type": "tag", "begin": '<tool_call>\n{"name": "' + n + '", "arguments": ', "content": {"type": "json_schema", "json_schema": {"type": "object"}}, "end": "}\n</tool_call>"} for n in names]
    form = {"type": "tags_with_separator", "separator": "\n", "at_least_one": True} if kind == "must" else {"type": "triggered_tags", "triggers": ["<tool_call>"]}
    return {"type": "structural_tag", "format": {**form, "stop_after_first": once, "tags": tags}}


def by_name(settings):
    """The settings that reached the model, by name."""
    out = {}
    while settings:
        place, size = settings[:2]
        assert place not in out, "a setting twice"
        out[place] = bytes(settings[2 : 2 + size]).decode()
        settings = settings[2 + size :]
    return {["temperature", "response_format", "reply_begins"][k]: v for k, v in out.items()}


def prompts(i):
    r = random.Random(f"prompt {seed} {i}")
    tools = some_tools(r) if r.random() < 0.85 else None
    sent, taken = talk_of(r, i, tools)
    b = {"messages": sent, "max_tokens": 1, "stream": r.random() < 0.3}
    offered = tools
    if tools:
        b["tools"] = tools
        if r.random() < 0.4:
            b["tool_choice"] = r.choice(["auto", None, "none"])
            offered = None if b["tool_choice"] == "none" else tools
        if r.random() < 0.3:
            b["parallel_tool_calls"] = r.choice([True, None])
    rule, forced = None, ""
    if offered and r.random() < 0.5:
        names, k = [t["function"]["name"] for t in tools], r.randrange(4)
        if k == 0:
            b["tool_choice"], rule, forced = "required", rule_of("must", False, names), ", required"
        elif k == 1:
            one = r.choice(names)
            b["tool_choice"], rule, forced = {"type": "function", "function": {"name": one}}, rule_of("must", True, [one]), ", a named function"
        elif k == 2:
            b["parallel_tool_calls"], rule, forced = False, rule_of("may", True, names), ", at most one call"
        else:
            b["parallel_tool_calls"], b["tool_choice"], rule, forced = False, "required", rule_of("must", True, names), ", required and at most one"
        if r.random() < 0.3:
            b["response_format"] = {"type": "text"}
        if r.random() < 0.3:
            b["temperature"] = 0.7
    want = ids_of(template.render(messages=taken, tools=offered, add_generation_prompt=True, enable_thinking=False))
    raw = http(written(r, b))
    got = read(send(B, raw, r.randrange(1, len(raw)) if r.random() < 0.3 else None))
    if len(want) + 1 > conf["context"]:
        return [("too long, and said so", None if got[0] == 400 and "maximum context" in got[1] else (raw, got))]
    if got[0] != 200:
        return [("prompt", (raw, got))]
    return [("prompt" + (" with tools" if offered else " without tools") + forced, ("prompt", tuple(want), raw, rule))]


WS = "[ \n\r\t]{0,16}"
BEGIN = re.compile(f'<tool_call>{WS}\\{{{WS}"name"{WS}:{WS}"([^"\\\\<\x00-\x1f]{{1,64}})"{WS},{WS}"arguments"{WS}:{WS}(?=\\{{)')
CLOSE = re.compile(f"{WS}\\}}?{WS}</tool_call>")
NEXT = re.compile(f"{WS}(?=<tool_call>)")


def parse(t):
    """What the page promises, read off the whole reply."""
    content, calls, at = "", [], 0
    while at < len(t):
        m = BEGIN.match(t, at)
        if not m:
            content, at = content + t[at], at + 1
            continue
        start = end = m.end()
        deep, quoted = 0, False
        while end < len(t):
            c = t[end]
            if quoted:
                if c == "\\":
                    end += 1
                elif c == '"':
                    quoted = False
            elif c == '"':
                quoted = True
            elif c in "{[":
                deep += 1
            elif c in "}]":
                deep -= 1
            end += 1
            if deep == 0 and not quoted:
                break
        if deep or quoted:
            return content, calls, (m[1], t[start:end])
        calls.append((m[1], t[start:end]))
        at = min(end, len(t))
        if close := CLOSE.match(t, at):
            at = close.end()
            gap = NEXT.match(t, at)
            if gap and BEGIN.match(t, gap.end()):
                at = gap.end()
    return content, calls, None


def closed(args):
    deep, quoted, skip = 0, False, False
    for c in args:
        if skip:
            skip = False
        elif quoted:
            skip, quoted = c == "\\", c != '"'
        elif c == '"':
            quoted = True
        else:
            deep += (c in "{[") - (c in "}]")
    return args != "" and deep == 0 and not quoted


def a_call(r):
    w = lambda: r.choice(["", " ", "\n", "  "])
    a = spaced(r, an_object(r))
    name = r.choice(NAMES + ["no such tool", "é"])
    if r.random() < 0.7:
        return f'<tool_call>\n{{"name": "{name}", "arguments": {a}}}\n</tool_call>'
    return f'<tool_call>{w()}{{{w()}"name"{w()}:{w()}"{name}"{w()},{w()}"arguments"{w()}:{w()}{a}{w()}{r.choice(["}", "}", ""])}{w()}</tool_call>'


ODD = ["<tool_call>", "</tool_call>", '<tool_call>\n{"name": "f"}\n</tool_call>', '<tool_call>\n{"arguments": {}, "name": "f"}\n</tool_call>', '<tool_call>\n{"name": "f", "arguments": "x"}\n</tool_call>',
       '<tool_call>\n{"name": "f", "arguments": {}}\nand', '<tool_call>\n{"name": "f", "arguments": {}, "id": 1}\n</tool_call>', '<tool_call>\n{"name": "", "arguments": {}}\n</tool_call>', "<tool<tool_call>"]


def complete_first(text, stops):
    data = text.encode()
    for end in range(1, len(data) + 1):
        for s in stops:
            if data[:end].endswith(s.encode()):
                return data[: end - len(s.encode())].decode()
    return None


def replies(i):
    r = random.Random(f"reply {seed} {i}")
    parts = []
    for _ in range(r.randrange(1, 5)):
        k = r.random()
        parts.append(a_call(r) if k < 0.6 else r.choice(ODD) if k < 0.72 else safe(words(r, 8)))
    said = ids_of(r.choice(["\n", "\n", "", " "]).join(parts))
    broken = r.random() < 0.25
    if broken:
        said = said[: r.randrange(1, len(said) + 1)]
    if len(said) > 230:
        return []
    b = {"messages": [{"role": "user", "content": "8888\n" + ",".join(map(str, said))}], "tools": some_tools(r), "stream": r.random() < 0.5}
    if r.random() < 0.2:
        b["temperature"] = 0.7
    if r.random() < 0.3:
        b["include_reasoning"] = r.choice([True, False])
    if r.random() < 0.3:
        b["chat_template_kwargs"] = {"enable_thinking": False}
    ended = "stop"
    if r.random() < 0.35:
        b["max_tokens"] = r.randrange(1, len(said) + 2)
        if b["max_tokens"] <= len(said):
            said, ended = said[: b["max_tokens"]], "length"
    text = words_of.decode(said, skip_special_tokens=False)
    if "\ufffd" in text:
        return []
    kind = "cut off" if ended == "length" else "broken off by the model" if broken else "whole"
    if r.random() < 0.3 and len(text) > 3:
        stops = [text[at : at + r.randrange(1, 7)] for at in [r.randrange(len(text)) for _ in range(r.choice([1, 2, 3]))]]
        stops = [s for s in stops if len(s.encode()) <= 64]
        b["stop"] = stops if len(stops) > 1 or r.random() < 0.5 else stops[0]
        cut = complete_first(text, stops)
        if cut is not None:
            text, ended, kind = cut, "stop", "ended at a stop text"
    offers = r.random() < 0.9
    if not offers:
        b["tool_choice"] = "none"
    content, calls, left = parse(text) if offers else (text, [], None)
    if left and b["stream"]:
        calls = calls + [left]
    elif left:
        content += '<tool_call>\n{"name": "' + left[0] + '", "arguments": ' + left[1]
    if left:
        ended, kind = "length", kind + ", a call left open"
    want = (200, content, calls, "tool_calls" if calls and ended == "stop" and damage != "finish" else ended)
    raw = http(written(r, b))
    got = read(send(B, raw))
    if len(got) > 2:
        assert len(set(got[4])) == len(got[4])
        got = got[:4]
        if damage == "half" and left and b["stream"]:
            got = (*got[:3], "tool_calls")
        half = got[3] == "tool_calls" and not all(closed(a) for _, a in got[2])
        extra = [("half a call as finished", (text, got) if half else None)]
        if i % 3 == 0:
            other = read(send(B, http(written(r, {**b, "stream": not b["stream"]}))))
            extra.append(("streamed and whole end alike", None if other[3] == got[3] else (text, got, other)))
    else:
        extra = []
    name = f"reply {kind}, " + ("tools kept from the model" if not offers else "calls" if calls else "no call") + (", streamed" if b["stream"] else "")
    return [(name, None if got == want else (text, want, got)), *extra]


ONE = json.loads((assets / "tokenizer.json").read_text())["model"]["vocab"]
PRINTED = [*range(33, 127), *range(161, 173), *range(174, 256)]
LETTER = {b: chr(b) for b in PRINTED} | {b: chr(256 + i) for i, b in enumerate(sorted(set(range(256)) - set(PRINTED)))}


def odd_bytes(i):
    """A model that draws tokens which are one byte and no text, 249 and 250 among them."""
    r = random.Random(f"bytes {seed} {i}")
    said, raw = [], b""
    call = r.random() < 0.3
    def text(t):
        nonlocal raw
        said.extend(ids_of(t))
        raw += t.encode()
    if call:
        text('<tool_call>\n{"name": "f", "arguments": {"x": "')
    for _ in range(r.randrange(1, 8)):
        b = r.choice([249, 250, 249, 250, 248, 251, 252, 254, 255, 128, 195])
        said.append(ONE[LETTER[b]])
        raw += bytes([b])
        if r.random() < 0.5:
            text(r.choice(["a", " word", "\n", "é", "0"]))
    if call:
        text('"}}\n</tool_call>')
    want = raw.decode("utf-8", errors="replace")
    b = {"messages": [{"role": "user", "content": "8888\n" + ",".join(map(str, said))}], "stream": r.random() < 0.5}
    if not call:
        one, two = read(send(A, http(written(r, b)))), read(send(B, http(written(r, b))))
        ok = one[:4] == two[:4] == (200, want, [], "stop")
        out = [("single bytes, without tools", None if ok else (said, want, one, two))]
    else:
        out = []
    got = read(send(B, http(written(r, {**b, "tools": TOOL}))))
    content, calls, left = parse(want)
    out.append(("single bytes, with tools" + (" and a call" if call else ""), None if left is None and got[:4] == (200, content, calls, "tool_calls" if calls else "stop") else (said, want, got)))
    return out


CAN_T, SINGLE, EACH, WRITE = "can't make the model call a tool", "can't keep the model from calling several", "Each tool must have the type function", "can't be written for this model"
TOOL = [{"type": "function", "function": {"name": "f"}}]
HI = [{"role": "user", "content": "hi"}]
deep = 1
for _ in range(100):
    deep = [deep]
REFUSED = [("tool_choice", CAN_T, {"tool_choice": v, **t}) for v in ("required", {"type": "function", "function": {"name": "f"}}, "f") for t in ({}, {"tools": TOOL}) if not t or v == "f"]
REFUSED += [("tool_choice", "not among the tools", {"tools": TOOL, "tool_choice": {"type": "function", "function": {"name": "g"}}}),
            ("tools", "1 to 64 letters", {"tools": [{"type": "function", "function": {"name": "a b"}}], "tool_choice": "required"}),
            ("messages", "content must be a text", {"tools": TOOL, "tool_choice": "required", "messages": [{"role": "user", "content": None}]}),
            ("stop", "up to 32 texts", {"tools": TOOL, "tool_choice": "required", "stop": ["a"] * 33}),
            ("response_format", "while tools are offered", {"tools": TOOL, "tool_choice": "required", "response_format": {"type": "json_object"}}),
            ("response_format", "while tools are offered", {"tools": TOOL, "parallel_tool_calls": False, "response_format": {"type": "json_object"}})]
REFUSED += [("tools", EACH, {"tools": v}) for v in ([{"type": "web_search"}], [{"type": "function", "function": {}}], {"a": 1}, "x", [1], [{"function": {"name": "f"}}])]
REFUSED += [("tools", "more digits or another form", {"tools": Raw('[{"type":"function","function":{"name":"f","parameters":{"x":1e-05}}}]')}),
            ("tools", "same name twice", {"tools": Raw('[{"type":"function","function":{"name":"f","name":"g"}}]')}),
            ("tools", "nested too deeply", {"tools": [{"type": "function", "function": {"name": "f", "parameters": deep}}]})]
SCHEMA = {"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "object"}}}
REFUSED += [("response_format", "while tools are offered", {"tools": TOOL, "response_format": v, **t}) for v in (SCHEMA, {"type": "json_object"}) for t in ({}, {"stop": "x"})]
REFUSED += [("messages", WRITE, {"tools": TOOL, "messages": m}) for m in (
    [{"role": "user", "content": "a <tool_call> b"}], [{"role": "user", "content": "<|im_end|>"}], [{"role": "system", "content": "</think>"}, *HI],
    HI + [{"role": "assistant", "content": "x"}], HI + [{"role": "assistant", "tool_calls": [{"type": "function", "function": {"name": "a b", "arguments": "{}"}}]}, {"role": "tool", "content": "7"}])]
REFUSED += [("messages", "role must be", {"tools": TOOL, "messages": [{"role": "robot", "content": "x"}]}), ("messages", "content must be a text", {"tools": TOOL, "messages": [{"role": "user", "content": None}]}),
            ("messages", "content must be a text", {"tools": TOOL, "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "x"}}]}]}),
            ("messages", "A tool call must have", {"messages": HI + [{"role": "assistant", "tool_calls": [{"type": "custom"}]}, *HI]}),
            ("messages", "Messages must be", {"tools": TOOL, "messages": []}) if False else ("messages", "", {"tools": TOOL, "messages": []}),
            ("stop", "up to 32 texts", {"tools": TOOL, "stop": ["a"] * 33}), ("include_reasoning", "must be true or false", {"tools": TOOL, "include_reasoning": 1}),
            ("chat_template_kwargs", "with the value false", {"tools": TOOL, "chat_template_kwargs": {"enable_thinking": True}}),
            ("frobnicate", "", {"tools": TOOL, "frobnicate": 1}), ("n", "", {"tools": TOOL, "n": 2}), ("max_tokens", "", {"tools": TOOL, "max_tokens": 5000})]


def refusals(i):
    r = random.Random(f"refused {seed} {i}")
    name, why, change = REFUSED[i % len(REFUSED)]
    b = {"messages": HI, **change}
    if r.random() < 0.3:
        b["stream"] = True
    wire = send(B, http(written(r, b)))
    try:
        e = json.loads(wire.partition(b"\r\n\r\n")[2])["error"]
        ok = b" 400 " in wire.split(b"\r\n")[0] and e["param"] == name and why in e["message"] and not plain(wire).startswith(b"WRONG")
    except Exception:
        ok = False
    return [("refused with a reason: " + name, None if ok else (show(b), wire[-400:]))]


STOPS = [["a", "e"], ["é", "the", " 1"], [], "x", "é" * 30, ["a"] * 33, 7, Raw("[ ]")]
OTHER = [("frobnicate", 1), ("top_p", 0.5), ("n", 2), ("temperature", "hot"), ("model", "other"), ("messages", []), ("messages", [{"role": "robot", "content": "x"}]), ("max_tokens", 5000), ("logprobs", True), ("stream", 3)]


def without(i):
    r = random.Random(f"without {seed} {i}")
    talk = [{"role": "system", "content": words(r, 12)}] if r.random() < 0.3 else []
    for _ in range(r.randrange(3)):
        talk += [{"role": "user", "content": words(r, 20)}, {"role": "assistant", "content": words(r, 20)}]
    t = f"{i} " + words(r, 30)
    talk.append({"role": "user", "content": t if r.random() < 0.8 else [{"type": "text", "text": t}]})
    b = {"messages": talk}
    for name, chance, values in (("temperature", 0.4, [0, 0.7, 1.5]), ("max_tokens", 0.5, [1, 5, 30, 200]), ("stream", 0.4, [True, False]), ("tools", 0.2, [None, []]), ("tool_choice", 0.3, ["auto", "none", None]),
                                 ("parallel_tool_calls", 0.3, [True, False, None]), ("stop", 0.4, STOPS), ("include_reasoning", 0.3, [True, False, None, 1]),
                                 ("response_format", 0.2, [{"type": "text"}, None, SCHEMA, {"type": "json_object"}, {"type": "json_schema"}]), ("chat_template_kwargs", 0.3, [{"enable_thinking": False}, {"enable_thinking": True}, {}, None])):
        if r.random() < chance:
            b[name] = r.choice(values)
    if r.random() < 0.15:
        b.update([r.choice(OTHER)])
    raw = http(written(r, b))
    one, two = send(A, raw), send(B, raw, r.randrange(1, len(raw)) if r.random() < 0.2 else None)
    x, y = read(one), read(two)
    if x[0] == 200 and b.get("stream"):
        same = x == y
    else:
        same = plain(one) == plain(two)
    return [("without tools, " + ("answered" if x[0] == 200 else "refused"), None if same else (raw, one[-500:], two[-500:]))]


(A, _), (B, place) = start(today, 18377, 0), start(new, 18378, int(damage == "model"))
seen, wrong, shown, wanted = collections.Counter(), collections.Counter(), 0, []


def note(kind, why):
    global shown
    seen[kind] += 1
    if why is not None:
        wrong[kind] += 1
        shown += 1
        if shown <= 10 and not damage:
            print("DIFFERENT", kind, str(why)[-1800:])


try:
    for raw in (b"GET /health HTTP/1.1\r\n\r\n", b"GET /v1/models HTTP/1.1\r\n\r\n", b"POST /x HTTP/1.1\r\nContent-Length: 2\r\n\r\n{}", http('{"model":'), http("[]"), http("{}")):
        note("pages and broken ones", None if plain(send(A, raw)) == plain(send(B, raw)) else (raw, send(A, raw), send(B, raw)))
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for ask, n in ((without, count), (prompts, count), (replies, 2 * count), (odd_bytes, count // 5), (refusals, 4 * len(REFUSED))):
            for told in pool.map(ask, range(n)):
                for kind, why in told:
                    if why is not None and why[0] == "prompt":
                        wanted.append((kind, *why[1:]))
                    else:
                        note(kind, why)
finally:
    for p in servers:
        p.send_signal(signal.SIGINT)
    codes = [p.wait(60) for p in servers]
logged = collections.defaultdict(list)
for line in (place / "prompts").read_text().splitlines():
    whole, settings = json.loads(line)
    logged[tuple(whole)].append(by_name(settings))


def fits(ids, rule):
    if damage == "rule" and rule:
        rule = {**rule, "format": {**rule["format"], "stop_after_first": not rule["format"]["stop_after_first"]}}
    return any((rule is None and "response_format" not in s and "reply_begins" not in s) or
               (rule is not None and "response_format" in s and json.loads(s["response_format"]) == rule and json.loads(s["reply_begins"]) == {"from": len(ids)}) for s in logged.get(ids, []))


for kind, ids, raw, rule in wanted:
    note(kind, None if fits(ids, rule) else (raw, rule, logged.get(ids), words_of.decode(list(ids), skip_special_tokens=False)))
print("exits", codes)
if any(codes):
    wrong["exits"] += 1
for kind in sorted(seen):
    print(f"{seen[kind]:6} {kind}" + (f"   DIFFERENT {wrong[kind]}" if wrong[kind] else ""))
print("requests", sum(seen.values()), "different", sum(wrong.values()))
sys.exit(0 if bool(sum(wrong.values())) == bool(damage) else 1)
