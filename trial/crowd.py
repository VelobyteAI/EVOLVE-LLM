import collections, concurrent.futures, json, random, re, signal, socket, subprocess, sys, tempfile, time
from pathlib import Path

today, gated = sys.argv[1:]
root = Path(__file__).resolve().parent.parent
work = Path(tempfile.mkdtemp())
PLACES = 4
bad = 0


def config(name, port, slow, numbers=None):
    run = json.loads((root / "configs/qwen3-cpu.json").read_text())
    run.update(port=port, capacity=PLACES, max_tokens=60, default_tokens=60)
    run["callable"]["config"] = {"command": ["python3", "{root}/callables/process/serve.py", "{root}/trial/model.py"], "slow": slow}
    if numbers:
        run["numbers"] = numbers
    path = root / f"configs/trial-{name}.json"
    path.write_text(json.dumps(run))
    return path


def prepared(name, worker, conf):
    subprocess.run([root / "prepare", worker, conf, work / name], check=True, stdout=subprocess.DEVNULL)
    return work / name


class Server:
    def __init__(self, name, worker, port, slow, numbers=None):
        self.port, conf = port, config(name, port, slow, numbers)
        self.process = subprocess.Popen([root / "serve", prepared(name, worker, conf), conf], stdout=subprocess.PIPE, stderr=open(work / f"{name}.err", "w"), text=True)
        for line in self.process.stdout:
            if line.startswith("ready"):
                return
        sys.exit(f"{name} did not start: " + (work / f"{name}.err").read_text()[-800:])

    def ends(self):
        self.process.send_signal(signal.SIGINT)
        return self.process.wait(60)

    def send(self, raw, leaves=None):
        with socket.create_connection(("127.0.0.1", self.port), timeout=120) as s:
            s.sendall(raw)
            if leaves is not None:
                time.sleep(leaves)
                return None
            out = b""
            while got := s.recv(65536):
                out += got
            return out


def http(path, body):
    body = json.dumps(body).encode()
    return b"POST %s HTTP/1.1\r\nHost: a\r\nContent-Length: %d\r\n\r\n" % (path, len(body)) + body


def read(wire):
    head, _, body = wire.partition(b"\r\n\r\n")
    status = int(head.split()[1])
    if status != 200:
        return status, wire
    if b"text/event-stream" not in head:
        reply = json.loads(body)
        return status, reply["choices"], reply["usage"]
    lines = [line[6:] for line in body.split(b"\n") if line.startswith(b"data: ")]
    assert lines[-1].strip() == b"[DONE]", lines[-1]
    text, why, usage = "", None, None
    for line in map(json.loads, lines[:-1]):
        for choice in line["choices"]:
            text += choice.get("text") or choice.get("delta", {}).get("content") or ""
            why = choice["finish_reason"] or why
        usage = line.get("usage") or usage
    return status, text, why, usage


CHAT, COMPLETIONS = b"/v1/chat/completions", b"/v1/completions"
TOOLS = [{"type": "function", "function": {"name": "f", "description": "d", "parameters": {"type": "object", "properties": {}}}}]
KINDS = ["chat", "chat, streamed", "tools", "tools, streamed", "stop texts", "reasoning shown", "completions", "completions, streamed", "a field unknown"]


def request(kind, i):
    text = f"{i} " + "word " * (i % 23)
    body = {"messages": [{"role": "user", "content": text}]}
    if "completions" in kind:
        body = {"prompt": text}
    body.update({"tools": {"tools": TOOLS}, "stop": {"stop": ["e", "a"]}, "reas": {"include_reasoning": True}, "a fi": {"frobnicate": 1}}.get(kind.split(",")[0][:5].strip() if kind.startswith("tools") else kind[:4], {}))
    if "streamed" in kind:
        body["stream"] = True
    return http(COMPLETIONS if "completions" in kind else CHAT, body)


def check(name, right, said=""):
    global bad
    bad += not right
    print("CROWD", "ok  " if right else "FAIL", name, said, flush=True)


def all_at_once(server, asked, most, before=lambda i: 0, leaves=lambda i: None):
    def one(i):
        time.sleep(before(i))
        return server.send(asked[i], leaves(i))
    with concurrent.futures.ThreadPoolExecutor(most) as pool:
        return list(pool.map(one, range(len(asked))))


def statuses(wires):
    return dict(sorted(collections.Counter(read(w)[0] if w is not None else "left" for w in wires).items(), key=str))


numbers = json.loads((Path(gated) / "opened/today.json").read_text())
limited = lambda most: {**numbers, "waiting_limit.most": most}
asked = [(KINDS[i % len(KINDS)], request(KINDS[i % len(KINDS)], i)) for i in range(180)]
raws = [raw for _, raw in asked]
quick = Server("open", today, 18401, 0.002)
alone = [read(w) for w in all_at_once(quick, raws, 3)]
check("the server without a gate answers everything alone", all(a[0] == (400 if k == "a field unknown" else 200) for (k, _), a in zip(asked, alone)), str(collections.Counter(a[0] for a in alone)))
check("and the same in a crowd", [read(w) for w in all_at_once(quick, raws, 60)] == alone)
check("it ends well", quick.ends() == 0)

long_ones = [http(CHAT, {"messages": [{"role": "user", "content": f"long {i}"}]}) for i in range(40)]
for most in (0, 1, 8):
    server = Server(f"limit-{most}", gated, 18402, 0.1, limited(most))
    fits = PLACES + most
    got = statuses(all_at_once(server, long_ones[:fits], fits))
    check(f"limit {most}: {fits} at once are all answered", got == {200: fits}, str(got))
    got = statuses(all_at_once(server, long_ones[: fits + 1], fits + 1))
    check(f"limit {most}: of {fits + 1} at once exactly one is refused", got == {200: fits, 429: 1}, str(got))
    check("it ends well", server.ends() == 0)

server = Server("crowd", gated, 18403, 0.004, limited(8))
dice = random.Random(7)
starts, goes = [dice.random() * 3 for _ in raws], [dice.choice([None] * 6 + [0.01, 0.2]) for _ in raws]
for round_ in range(3):
    wires = all_at_once(server, raws, 180, starts.__getitem__, goes.__getitem__)
    seen, wrong, pages = collections.Counter(), 0, set()
    for (kind, _), wire, base in zip(asked, wires, alone):
        if wire is None:
            seen[kind, "left"] += 1
            continue
        got = read(wire)
        seen[kind, got[0]] += 1
        if got[0] == 429:
            pages.add(wire)
        if got[0] == 429 and base[0] == 400 or got[0] != 429 and got != base:
            wrong += 1
            print("CROWD      DIFFERENT", kind, base, got)
    check(f"round {round_}: everybody gets the reply they get alone, or the refusal", wrong == 0, str(statuses(wires)))
    check("some were refused and some answered", 0 < sum(n for (_, s), n in seen.items() if s == 429) < len(raws) - 40)
    check("every refusal is the same page", len(pages) == 1, str(pages))
    check("somebody of each kind was refused", {k for k, s in seen if s == 429} == set(KINDS[:-1]), str({k: n for (k, s), n in seen.items() if s == 429}))
    quiet = [read(w) for w in all_at_once(server, raws, 3)]
    check("afterwards nobody is refused and all is as alone", quiet == alone)
check("it ends well", server.ends() == 0)

server = Server("largest", gated, 18404, 0.002, limited(4294967295))
check("with the largest limit nobody is refused", [read(w) for w in all_at_once(server, raws, 180)] == alone)
check("it ends well", server.ends() == 0)

load = work / "load.jsonl"
load.write_text("".join(json.dumps({"at": 0, "content": f"load {i}", "max_tokens": 40}) + "\n" for i in range(40)))
conf = root / "configs/trial-limit-8.json"
for switch in [], ["--refusals"]:
    done = subprocess.run([root / "measure", *switch, work / "limit-8", conf, load], capture_output=True, text=True)
    said = (done.stdout + done.stderr).strip().splitlines()[-1]
    check(f"measure {' '.join(switch)}", (done.returncode == 0) == bool(switch) and ("of 40" in said) == bool(switch), said[:260])
sys.exit(bad > 0)
