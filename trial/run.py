import http.client, json, os, shutil, signal, subprocess, sys, tempfile, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

image, config = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
root, place, port = Path(__file__).resolve().parents[1], Path("/tmp/two-copies"), json.loads(config.read_text())["port"]
parts = (image / "callable.conf").read_text().split("\n")
assert len(parts) == 6, parts
wrong, open_now, ends = [], set(), {}


def check(what, good, more=""):
    print(("ok   " if good else "FAIL ") + what, more, flush=True)
    good or wrong.append(what)


def ask(request):
    try:
        return asked(request)
    finally:
        open_now.discard(request["content"])
        ends[request["content"]] = time.monotonic()


def asked(request):
    text, end, trouble = "", None, None
    body = {"messages": [{"role": "user", "content": request["content"]}], "max_tokens": request["max_tokens"], "stream": True, **request["more"]}
    status = None
    try:
        time.sleep(request["at"])
        link = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
        link.request("POST", "/v1/chat/completions", json.dumps(body))
        reply = link.getresponse()
        status = reply.status
        open_now.add(request["content"])
        if status != 200:
            return status, "", None, reply.read().decode()[:300]
        for line in reply:
            if line.startswith(b"data: "):
                data = line[6:].strip()
                if data == b"[DONE]":
                    return status, text, end, trouble
                part = json.loads(data)
                if "error" in part:
                    trouble = json.dumps(part)[:300]
                    continue
                choice = part["choices"][0]
                text += choice["delta"].get("content", "") or ""
                end = choice.get("finish_reason") or end
        return status, text, end, trouble or "the stream ended without [DONE]"
    except Exception as error:
        return status, text, end, f"{type(error).__name__}: {error}"


def load(shift=0):
    out = []
    for i in range(24):
        n = i + shift
        more = {} if n % 3 else {"temperature": 0.7, "seed": n}
        words = 250 if n % 5 == 4 else 12
        out.append({"content": " ".join(f"{n} word{(j * 7 + n) % 97}" for j in range(words)), "max_tokens": 180 + 9 * (n % 8), "at": 0.03 * i, "more": more})
    return out


class Server:
    def __init__(self, copies):
        shutil.rmtree(place, ignore_errors=True)
        place.mkdir()
        self.folder = Path(tempfile.mkdtemp()) / "image"
        shutil.copytree(image, self.folder)
        (self.folder / "offline.verdict").chmod(0o755)
        (self.folder / "callable.conf").write_text("\n".join(parts[:3 * copies]))
        self.said = open(self.folder / "said", "w+")
        self.process = subprocess.Popen([root / "serve", self.folder, config], stdout=subprocess.PIPE, stderr=self.said, text=True)
        assert "ready" in self.process.stdout.readline(), (self.folder / "said").read_text()

    def replies(self, requests, during=lambda: None):
        with ThreadPoolExecutor(len(requests) + 1) as pool:
            ends.clear()
            side = pool.submit(during)
            found = list(pool.map(ask, requests))
            side.result()
        return found

    def steps(self, name):
        path = place / f"{name}.steps"
        return len(path.read_text().split()) if path.exists() else 0

    def stop(self):
        if self.process.poll() is None:
            self.process.send_signal(signal.SIGINT)
        code = self.process.wait(60)
        return code, [line for line in (self.folder / "said").read_text().split("\n") if line and not line.startswith("callable ")]


killed = []


def kill(name, good):
    def now():
        time.sleep(0.9)
        if good:
            (place / f"{name}.dead").touch()
        killed.append((time.monotonic(), len(open_now)))
        os.kill(int((place / f"{name}.pid").read_text()), signal.SIGKILL)
    return now


def cut_short(what):
    at, count = killed[-1]
    after = sum(end > at for end in ends.values())
    check(f"{what}: replies were open at the kill", count > 3, f"open {count}, ended after it {after}, the last {max(ends.values()) - at:.1f} s after it")


def same(what, found, wanted):
    off = [(i, f[0], f[2], f[3], len(f[1]), len(w[1])) for i, (f, w) in enumerate(zip(found, wanted)) if f != w]
    check(what, not off, off[:6] or "")


first, more = load(), load(100)
server = Server(1)
wanted, wanted_more = server.replies(first), server.replies(more)
print("one copy:", Counter((w[0], w[2], w[3]) for w in wanted + wanted_more), "distinct replies", len({w[1] for w in wanted + wanted_more}))
check("every question has its own reply", len({w[1] for w in wanted + wanted_more}) == 48)
check("one copy answers all", all(w[0] == 200 and w[2] and not w[3] and w[1] for w in wanted + wanted_more))
print(server.stop())

server = Server(2)
same("two copies tell what one tells", server.replies(first), wanted)
check("both copies computed", server.steps("first") > 20 and server.steps("second") > 20, (server.steps("first"), server.steps("second")))
print(server.stop())

for name in ("second", "first"):
    server = Server(2)
    pid = []
    def during():
        pid.append((place / f"{name}.pid").read_text())
        kill(name, False)()
    same(f"the process of the {name} copy killed once: every reply the same", server.replies(first, during), wanted)
    cut_short(name)
    check(f"the {name} copy came back", (place / f"{name}.pid").read_text() != pid[0])
    before = server.steps(name)
    same("and the next ones too", server.replies(more), wanted_more)
    check("and it computes again", server.steps(name) > before)
    print(server.stop())

server = Server(2)
same("the second copy given up: every reply the same", server.replies(first, kill("second", True)), wanted)
cut_short("second given up")
before = server.steps("second")
same("and the next ones too, from the first alone", server.replies(more), wanted_more)
check("the second computes no more", server.steps("second") == before)
print(server.stop())

server = Server(2)
def watch():
    kill("first", True)()
    server.process.wait(100)
    gone.append(time.monotonic())


gone = []
late = [{**r, "at": 1.2 + 0.7 * i, "max_tokens": 40} for i, r in enumerate(more[:12])]
found = server.replies(first + late, watch)
lost_at = killed[-1][0]
print("asked after the kill, while the others finished:")
for r, f in zip(late, found[len(first):]):
    print("  ", round(r["at"], 1), "->", f[0], f[2], f[3], len(f[1]), "characters, heard", round(ends[r["content"]] - lost_at, 1), "s after the kill")
found = found[:len(first)]
cut_short("first given up")
print("the server ended", round(gone[0] - killed[-1][0], 2), "s after the kill")
print("the first copy given up, what the clients see:")
for (status, text, end, trouble), w in zip(found, wanted):
    print("  ", status, end, trouble, "text is a start of the right one" if w[1].startswith(text) else "WRONG TEXT", len(text), "of", len(w[1]))
check("no client gets a wrong text", all(w[1].startswith(f[1]) for f, w in zip(found, wanted)))
check("no client that got only a part is told it is whole", all(f[1] == w[1] or not f[2] or f[3] for f, w in zip(found, wanted)))
time.sleep(1)
print("asked afterwards:", ask(first[0]))
print(server.stop())
sys.exit(bool(wrong))
