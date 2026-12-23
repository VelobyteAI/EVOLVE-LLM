"""Asks a real model behind today's worker, then behind the one that answers five kinds more, and compares."""
import http.client, json, shutil, signal, subprocess, sys, tempfile
from pathlib import Path

today, new, config_path, library = sys.argv[2:6]
root = Path(sys.argv[1]).resolve()
rest = sys.argv[6:]
complete = "--complete" in rest
rest = [x for x in rest if x != "--complete"]
config = json.loads(Path(config_path).read_text())
port, failed = config["port"], []
MOST = 96
ASKED = ["Name three rivers in Europe and one fact about each.", "Write a short poem about rain.", "What is 17 times 23? Explain each step.", "List five fruits, one per line.",
         "Explain what a proof is to a child.", "Write a Python function that reverses a list.", "Translate 'good morning' into French, German and Spanish.", "Why is the sky blue?",
         "Describe a bridge in two sentences.", "Give me a recipe for pancakes.", "What does HTTP status 404 mean?", "Tell me about the city of Paris."]


class Worker:
    def __init__(self, image, line):
        self.place = Path(tempfile.mkdtemp()) / "image"
        shutil.copytree(image, self.place)
        (self.place / "offline.verdict").chmod(0o755)
        (self.place / "callable.conf").write_text("\n".join([str(Path(library).resolve()), line, "trusted"]))
        self.said = self.place / "said"

    def __enter__(self):
        self.process = subprocess.Popen([root / "serve", self.place, config_path], stdout=subprocess.PIPE, stderr=open(self.said, "w"), text=True)
        if "ready" not in self.process.stdout.readline():
            print(self.said.read_text()[-1500:])
            sys.exit("FAIL a worker did not start")
        return self

    def __exit__(self, *_):
        self.process.send_signal(signal.SIGINT)
        code = self.process.wait(120)
        if code:
            failed.append("exit")
            print(f"FAIL 9 a worker ended with exit {code}")

    def ask(self, prompt, **fields):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=600)
        c.request("POST", "/v1/chat/completions", json.dumps({"messages": [{"role": "user", "content": prompt}], "max_tokens": MOST, **fields}))
        a = c.getresponse()
        body = a.read()
        if a.status != 200:
            return a.status, json.loads(body)["error"]
        if not fields.get("stream"):
            one = json.loads(body)["choices"][0]
            return 200, one["message"]["content"], one["finish_reason"]
        text, why, lines = "", None, [l[6:] for l in body.split(b"\n") if l.startswith(b"data: ")]
        if lines[-1].strip() != b"[DONE]":
            return 200, "a stream without its end", None
        for one in (json.loads(l)["choices"][0] for l in lines[:-1]):
            text, why = text + (one["delta"].get("content") or ""), one["finish_reason"] or why
        return 200, text, why


def check(name, asked, wrong):
    if not asked or wrong:
        failed.append(name)
    print(f"{'FAIL' if wrong or not asked else 'ok  '} {name}: {asked} asked, {len(wrong)} wrong")
    for prompt, want, got in wrong[:3]:
        print("     ", prompt[:60], "\n       wanted", repr(want)[-260:], "\n       got   ", repr(got)[-260:])


def cut(text, stops):
    data, hits = text.encode(), []
    for at, stop in enumerate(s.encode() for s in stops):
        i = data.find(stop)
        if i >= 0:
            hits.append((i + len(stop), at, i) if complete else (i, at, i))
    return (200, data[: min(hits)[2]].decode(errors="replace"), "stop") if hits else None


def compare(rows):
    return len(rows), [(p, want, got) for p, want, got in rows if want != got]


def main():
    line = rest[0] if rest else json.dumps(config["callable"]["config"]).replace("{root}", str(root))
    with Worker(today, line) as w:
        base = [(p, w.ask(p)) for p in ASKED]
        again = [(p, w.ask(p)) for p in ASKED]
        one = [(p, r, r[1][8:12]) for p, r in base if r[0] == 200 and len(r[1]) > 30]
        ended = [(p, s, w.ask(p, stop=s)) for p, _, s in one]
        refused = [w.ask(ASKED[0], **f)[0] for f in ({"stop": ["a", "b"]}, {"include_reasoning": True})]
    line = rest[1] if len(rest) > 1 else line
    with Worker(new, line) as w:
        check("0 the same question twice, today's worker", *compare([(p, a[1], b[1]) for (p, a), (_, b) in zip(base, again)]))
        check("1 a plain question", *compare([(p, r, w.ask(p)) for p, r in base]))
        check("2 one short stop text, as today", *compare([(p, r, w.ask(p, stop=s)) for p, s, r in ended]))
        rows = []
        for n, (p, r) in enumerate(base):
            fields = [{"include_reasoning": True}, {"chat_template_kwargs": {"enable_thinking": False}}, {"stop": ["\x02\x03", "\x04\x05"]}][n % 3]
            rows.append((p, r, w.ask(p, **fields)))
        check("3 fields that change nothing", *compare(rows))
        rows = []
        for p, r, _ in one:
            t = r[1]
            stops = [t[20:26], t[14:17], "\x02"]
            rows.append((p, cut(t, stops), w.ask(p, stop=stops)))
        check("4 a list of stop texts", *compare(rows))
        rows = []
        for p, r, _ in one:
            t = r[1]
            for pair in ([t[10:20], t[13:15]], [t[13:15], t[10:20]], [t[10:20], t[19:20]], [t[19:20], t[10:20]]):
                rows.append((p, cut(t, pair), w.ask(p, stop=pair)))
        check("5 stop texts that overlap", *compare(rows))
        rows = []
        for p, r, _ in one:
            stops = [r[1][20:26], "\x02"]
            rows += [(p, r, w.ask(p, stream=True)), (p, cut(r[1], stops), w.ask(p, stream=True, stop=stops))]
        check("6 streams", *compare(rows))
        rows = []
        for name, value in (("tools", [{"type": "function", "function": {"name": "f"}}]), ("chat_template_kwargs", {"enable_thinking": True}), ("stop", ["a"] * 33), ("include_reasoning", "yes")):
            got = w.ask(ASKED[0], **{name: value})
            rows.append((name, (400, name), (got[0], got[1].get("param") if got[0] != 200 else got[1])))
        check("7 values that are not served", *compare(rows))
        check("8 no sign of thinking", *compare([(p, False, "think>" in r[1]) for p, r in base]))
    check("9 today's worker refuses the new kinds", *compare([("", 400, r) for r in refused]))
    sys.exit(1 if failed else 0)


main()
