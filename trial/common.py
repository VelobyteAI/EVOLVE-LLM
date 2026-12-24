import json, os, random, re, shutil, signal, socket, subprocess, tempfile, threading, time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def corpus(state):
    text = " ".join(p.read_text(errors="ignore") for p in sorted(Path(state).rglob("*.md"))[:400])
    return re.findall(r"[A-Za-z0-9_.,;:()'/-]+", text)


class Server:
    def __init__(self, state, image, config, draw=0, step=0.003, copy=False, base=None, ready=None):
        state, place = Path(state).resolve(), Path(base or tempfile.mkdtemp()) / "image"
        shutil.copytree(image, place)
        (place / "offline.verdict").chmod(0o755)
        self.log, self.port = Path(tempfile.mkdtemp()) / "calls", json.loads(Path(config).read_text())["port"]
        self.log.write_text("")
        command = {"command": ["python3", str(state / "callables/process/serve.py"), str(HERE / "clock.py")], "log": str(self.log), "step": step,
                   "draw": draw, "budget": 2048, "copy": copy}
        (place / "callable.conf").write_text("\n".join([str(state / "build/callables/process.so"), json.dumps(command), "trusted"]))
        place = ready(place) if ready else place
        self.process = subprocess.Popen([state / "serve", place, config], stdout=subprocess.PIPE, text=True)
        assert "ready" in self.process.stdout.readline()
        kids = Path(f"/proc/{self.process.pid}/task/{self.process.pid}/children").read_text().split()
        self.worker = next(int(k) for k in kids if "offline" in Path(f"/proc/{k}/cmdline").read_text())

    def connect(self):
        return socket.create_connection(("127.0.0.1", self.port))

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def close(self):
        self.process.send_signal(signal.SIGINT)
        return self.process.wait(120)


def http(messages, most):
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]
    body = json.dumps({"messages": messages, "max_tokens": most, "stream": True}).encode()
    return b"POST /v1/chat/completions HTTP/1.1\r\nHost: a\r\nContent-Length: %d\r\n\r\n" % len(body) + body


def drain(s, heard=None):
    try:
        while part := s.recv(65536):
            if heard is not None:
                heard.append(part)
    except OSError:
        pass


def reader(s):
    heard = []
    t = threading.Thread(target=drain, args=(s, heard), daemon=True)
    t.start()
    return t, heard


def streams(server, count, start=""):
    out = []
    for _ in range(count):
        s = server.connect()
        s.sendall(http(f"{start} {random.random()} stream", 3000))
        reader(s)
        out.append(s)
    return out


def burst(server, raws):
    new = []
    for raw in raws:
        s = server.connect()
        s.sendall(raw[:-1])
        new.append(s)
    time.sleep(0.2)
    at = time.monotonic(), time.time()
    for s, raw in zip(new, raws):
        s.sendall(raw[-1:])
    return at, new, [reader(s) for s in new]
