"""play.py REPO WORKER LIBRARY OUT: `answering` with a store, without a card. One worker, started with a store and without, and nothing else differs.

First every chat has one turn before any has the next, one request at a time, so what the model computes and loads belongs to one request.
What a turn can find is the longest beginning that its prompt shares with an earlier prompt; the model notes every prompt, so this is counted and not believed.
Then the same number of new chats, eight at once, to compare the replies only."""
import atexit, collections, concurrent.futures, http.client, json, os, random, shutil, signal, subprocess, sys, tempfile, time
from os.path import commonprefix
from pathlib import Path
from tokenizers import Tokenizer

repo, worker, library, out = (Path(a).resolve() for a in sys.argv[1:5])
here = Path(__file__).resolve().parent
conf = json.loads((repo / "configs/qwen3-gpu-vllm-small.json").read_text())
words_of = Tokenizer.from_file(str(Path(conf["assets"]).expanduser() / "tokenizer.json"))
SEATS, PLACES, SHORT, SLACK, BLOCK = 4, 64, 100, 8, 4
GAIN = 64  # the second number of min_write_back in the selection's back: a text that adds fewer tokens to what is stored isn't saved
GOOD = [i for i in range(1000, 20000) if (w := words_of.decode([i])).startswith(" ") and w[1:].isascii() and w[1:].isalpha()][:3000]
assert len(GOOD) > 1000, "too few plain words in the tokenizer"
wrong, servers = [], []
atexit.register(lambda: [stop(s) for s in servers])


def tell(ok, *what):
    if not ok:
        wrong.append(what[0])
        print("NOT RIGHT", *(str(w)[:400] for w in what), sep="\n    ", flush=True)


def stop(server):
    if server.poll() is None:
        server.send_signal(signal.SIGINT)
        try: server.wait(30)
        except subprocess.TimeoutExpired: server.kill(); server.wait()


class Worker:
    def __init__(self, name, port, **more):
        self.name, self.port, place = name, port, Path(tempfile.mkdtemp()) / name
        shutil.copytree(worker, place)
        (place / "offline.verdict").chmod(0o755)
        (place / "good").write_text(json.dumps(GOOD))
        self.events, self.errors, self.read = place / "events", out / f"{name}.err", 0
        self.events.touch()
        # "draw": 0 as in the configurations for vLLM: tokens that the callable draws by itself are unknown to the keeper
        config = {"command": ["python3", str(repo / "callables/process/serve.py"), str(here / "model.py")], "good": str(place / "good"), "events": str(self.events), "draw": 0, **more}
        (place / "callable.conf").unlink(missing_ok=True)
        (place / "callable.conf").write_text("\n".join([str(library), json.dumps(config), "trusted"]))
        own = {**conf, "port": port, "capacity": SEATS, "context": 4096, "max_tokens": 1024}
        if (place / "opened/today.json").exists(): own["numbers"] = json.loads((place / "opened/today.json").read_text())
        (place / "whole.json").unlink(missing_ok=True)
        (place / "conf.json").write_text(json.dumps(own))
        self.server = subprocess.Popen([repo / "serve", place, place / "conf.json"], cwd=repo, stdout=subprocess.PIPE, stderr=open(self.errors, "w"), text=True)
        servers.append(self.server)
        if not any(line.startswith("ready") for line in iter(self.server.stdout.readline, "")):
            sys.exit(f"{name} did not start: " + self.errors.read_text()[-1500:])

    def ask(self, body):
        while True:
            link = http.client.HTTPConnection("127.0.0.1", self.port, timeout=120)
            link.request("POST", "/v1/chat/completions", json.dumps({"max_tokens": 40, "temperature": 0, **body}))
            answer = link.getresponse(); text = answer.read().decode(); link.close()
            if answer.status != 503: break
            time.sleep(0.02)
        if answer.status != 200: return {"status": answer.status, "said": text[-300:]}
        one = json.loads(text)
        return {"said": one["choices"][0]["message"].get("content") or "", "why": one["choices"][0]["finish_reason"], "prompt": one["usage"]["prompt_tokens"], "given": one["usage"]["completion_tokens"]}

    def noted(self):
        """What the model wrote down since the last time, once it has been quiet for a while: a call sent ahead may still be out."""
        size, quiet = -1, 0
        while quiet < 5:
            now = self.events.stat().st_size
            size, quiet = now, quiet + 1 if now == size else 0
            time.sleep(0.02)
        with open(self.events) as f:
            f.seek(self.read); lines = f.read(); self.read = f.tell()
        return [json.loads(line) for line in lines.splitlines()]


def tool(r, n, k):
    return {"type": "function", "function": {"name": f"look_up_{n}_{k}", "description": f"Number {n}-{k}. " + talk(r, 90), "parameters": {"type": "object", "properties": {"city": {"type": "string", "description": talk(r, 20)}}, "required": ["city"]}}}


def talk(r, count): return words_of.decode([r.choice(GOOD) for _ in range(count)]).strip()


def schema(*names):
    return {"type": "json_schema", "json_schema": {"name": "answer", "schema": {"type": "object", "properties": {n: {"type": "string"} for n in names}, "required": list(names), "additionalProperties": False}}}


# what a chat does in its third turn, and whether its text is then found
KINDS = {"plain": "all", "tools": "all", "schema": "all", "another schema": "all",
         "the first tool is another": "nothing", "the tools in another order": "nothing", "tool_choice none": "nothing", "the call comes back changed in a blank": "part"}
ROUND = ["plain", "tools", "schema", "the first tool is another", "tools", "the call comes back changed in a blank", "plain", "tool_choice none", "another schema", "the tools in another order", "schema", "the call comes back changed in a blank"]


class Chat:
    def __init__(self, n, kind, seed):
        r = self.dice = random.Random(f"{seed} {n}")
        self.n, self.kind, self.more = n, kind, {}
        self.has_tools = kind not in ("plain", "schema", "another schema")
        if self.has_tools:
            # no system message: it stands before the tools and would be found whatever they do
            self.messages, self.more = [], {"tools": [tool(r, n, k) for k in range(4)]}
        else:
            self.messages = [{"role": "system", "content": f"Chat {n}. " + talk(r, 300)}]
            if kind != "plain": self.more = {"response_format": schema("first", "second")}
        self.messages.append({"role": "user", "content": f"Question {n}. " + talk(r, 120)})

    def goes_on(self, turn, said):
        """The next request, after the reply to turn `turn`."""
        r = self.dice
        if turn == 1 and self.has_tools:
            call = {"id": f"call_{self.n}", "type": "function", "function": {"name": f"look_up_{self.n}_1", "arguments": '{"city": "' + talk(r, 2) + '"}'}}
            self.messages += [{"role": "assistant", "content": None, "tool_calls": [call]}, {"role": "tool", "tool_call_id": call["id"], "content": talk(r, 150)}]
            return
        self.messages += [{"role": "assistant", "content": said or "Nothing."}, {"role": "user", "content": talk(r, 30)}]
        if turn != 2: return
        if self.kind == "another schema": self.more = {"response_format": schema("third")}
        if self.kind == "the first tool is another": self.more["tools"][0]["function"]["description"] = "Changed. " + talk(r, 90)
        if self.kind == "the tools in another order": self.more["tools"].reverse()
        if self.kind == "tool_choice none": self.more["tool_choice"] = "none"
        if self.kind == "the call comes back changed in a blank":
            call = next(m for m in self.messages if m.get("tool_calls"))["tool_calls"][0]["function"]
            call["arguments"] = call["arguments"].replace('": "', '":"')


def shared(a, b): return len(commonprefix([a, b]))


def one_by_one(server, tell=tell):
    """Three turns of every chat. Returns for each turn what could be found and what was."""
    chats, before, held, rows = [Chat(n, kind, "alone") for n, kind in enumerate(ROUND)], {}, {}, []
    server.noted()
    for turn in 1, 2, 3:
        for chat in chats:
            answer = server.ask({"messages": chat.messages, **chat.more})
            seen = server.noted()
            row = {"chat": chat.n, "kind": chat.kind, "turn": turn, "answer": answer, "wrong": sum("wrong" in e for e in seen), "loaded": max((e["length"] for e in seen if "load" in e), default=0),
                   "loads": sum("load" in e for e in seen), "copied": sum(e["length"] for e in seen if "load" in e)}
            rows.append(row)
            if "status" in answer:
                tell(False, f"{server.name}: chat {chat.n} ({chat.kind}), turn {turn} was refused", answer)
                continue
            prompts = [e["prompt"] for e in seen if "prompt" in e]
            if not prompts:
                tell(False, f"{server.name}: chat {chat.n}, turn {turn}: the model saw no whole prompt")
                continue
            prompt = prompts[0]
            tell(len(prompt) == answer["prompt"], f"{server.name}: chat {chat.n}, turn {turn}: the prompt noted is not the one the server counted", len(prompt), answer["prompt"])
            computed = sum(max(0, min(e["start"] + e["count"], len(prompt)) - e["start"]) for e in seen if "row" in e)
            row |= {"prompt": len(prompt), "found": len(prompt) - computed, "last": len(before.get(chat.n, [])), "held": held.get(chat.n, 0),
                    "own": shared(prompt, before.get(chat.n, [])), "any": max((shared(prompt, p) for p in before.values()), default=0)}
            before[chat.n], held[chat.n] = prompt, len(prompt) + answer["given"]
            chat.goes_on(turn, answer["said"])
    return rows


def judged(rows, store):
    """What is wrong in the rows of a worker with a store, or without."""
    bad = []
    for row in rows:
        if row["turn"] == 1 or "found" not in row: continue
        what = f"chat {row['chat']} ({row['kind']}), turn {row['turn']}: {row}"
        find = KINDS[row["kind"]] if row["turn"] == 3 else "all"
        # first the prompts by themselves: do they share what we think they share?
        if find == "all" and row["own"] != row["last"] - BLOCK: bad.append(f"the prompt doesn't go on from the last one up to its think block: {what}")
        if find == "nothing" and row["own"] > SHORT: bad.append(f"the prompt shares more than the planted change leaves: {what}")
        if find == "part" and not SHORT < row["own"] < row["last"] - 100: bad.append(f"the blank changed something else: {what}")
        if store:
            # the last text went unsaved only if it added too little to the one that was found instead
            unsaved = row["found"] < row["own"] - SLACK and row["held"] - row["found"] < GAIN
            row["unsaved"] = unsaved
            least = 0 if find == "nothing" or unsaved else row["own"] - SLACK
            if not least <= row["found"] <= row["any"]: bad.append(f"not found what could be found, or more: {what}")
            if find != "nothing" and row["loaded"] < (row["found"] if unsaved else row["own"] - SLACK): bad.append(f"nothing was loaded: {what}")
        elif row["found"] > SHORT or row["loaded"]: bad.append(f"found without a store, so the chat had not lost its sequence: {what}")
    return bad


def at_once(server):
    chats, said, loads = [Chat(100 + n, kind, "at once") for n, kind in enumerate(ROUND * 2)], {}, 0
    server.noted()
    for turn in 1, 2, 3:
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            answers = list(pool.map(lambda c: server.ask({"messages": c.messages, **c.more}), chats))
        for chat, answer in zip(chats, answers):
            said[chat.n, turn] = answer
            tell("status" not in answer, f"{server.name}, eight at once: chat {chat.n}, turn {turn} was refused", answer)
            chat.goes_on(turn, answer.get("said"))
    seen = server.noted()
    return said, sum("load" in e for e in seen), sum("wrong" in e for e in seen)


out.mkdir(parents=True, exist_ok=True)
port = int(os.environ.get("PORT", 18390))
plain, store = Worker("plain", port), Worker("store", port + 1, places=PLACES)
alone = {w.name: one_by_one(w) for w in (plain, store)}
for worker_name, has in ("plain", False), ("store", True):
    for line in judged(alone[worker_name], has): tell(False, f"{worker_name}: {line}")
    tell(not any(r["wrong"] for r in alone[worker_name]), f"{worker_name}: a text in a sequence was not the one it should be")
for a, b in zip(alone["plain"], alone["store"]):
    tell(a["answer"] == b["answer"], f"chat {a['chat']} ({a['kind']}), turn {a['turn']}: another reply with the store", a["answer"], b["answer"])
crowd = {w.name: at_once(w) for w in (plain, store)}
tell(crowd["plain"][0] == crowd["store"][0], "eight at once: another reply with the store", [k for k in crowd["plain"][0] if crowd["plain"][0][k] != crowd["store"][0][k]][:10])
tell(crowd["store"][1] > 0, "eight at once: nothing was loaded, so this shows nothing about the store")
tell(crowd["plain"][2] == crowd["store"][2] == 0, "eight at once: a text in a sequence was not the one it should be")

# Would it be seen? A worker without a store judged as one with it, and a store that loses the last token of each text it loads.
tell(judged(alone["plain"], True), "the judge finds nothing wrong with a worker that has no store")
broken = one_by_one(Worker("broken", port + 2, places=PLACES, lost=1), tell=lambda *_: None)
tell(any(r["wrong"] for r in broken) and any(a["answer"] != b["answer"] for a, b in zip(alone["plain"], broken)), "a store that loses a token was not seen")

for server in list(servers): stop(server)
(out / "rows.json").write_text(json.dumps(alone))
table = collections.defaultdict(list)
for row in alone["store"]:
    if row["turn"] > 1 and "found" in row: table[f"turn {row['turn']}, {row['kind'] if row['turn'] == 3 else 'tools' if row['kind'] not in ('plain', 'schema', 'another schema') else 'no tools'}"].append(row)
for name, rows in sorted(table.items()):
    print(f"  {name}: of {sum(r['prompt'] for r in rows)} tokens of prompts {sum(r['found'] for r in rows)} were found")
print(f"  {sum(r.get('unsaved', False) for r in alone['store'])} times the last text was not saved, since it added fewer than {GAIN} tokens to an older one that was found instead")
back = [r for r in alone["store"] if r["loaded"] > SHORT]
print(f"  {len(back)} times a text came back: {sum(r['loads'] for r in back)} loads copied {sum(r['copied'] for r in back)} tokens for {sum(r['loaded'] for r in back)} that were found")
print(f"  eight at once: {crowd['store'][1]} texts loaded, {len(crowd['store'][0])} replies compared")
print(f"{len(wrong)} THINGS ARE NOT RIGHT" if wrong else "ALL RIGHT")
sys.exit(bool(wrong))
