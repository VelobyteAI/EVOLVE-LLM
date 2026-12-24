"""Streams run, then K clients send a prompt of L tokens at once. How long is there no call out?"""
import json, os, random, shutil, signal, socket, subprocess, sys, tempfile, threading, time
from pathlib import Path
name, image, config = sys.argv[1], sys.argv[2], json.loads(Path(sys.argv[3]).read_text())
root, port = Path(__file__).resolve().parent.parent, 18377
place = Path(tempfile.mkdtemp()) / "image"
shutil.copytree(image, place)
(place / "offline.verdict").chmod(0o755)
log = place / "calls"
config |= {"port": port, "context": 10240, "max_tokens": 4000, "default_tokens": 64, "capacity": 16, "request": 1 << 20}
command = {"command": ["python3", str(root / "callables/process/serve.py"), str(root / "trial/clock.py")], "log": str(log), "step": 0.003, "draw": 0, "budget": 2048}
(place / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps(command), "trusted"]))
(place / "conf.json").write_text(json.dumps(config))
server = subprocess.Popen([root / "serve", place, place / "conf.json"], stdout=subprocess.PIPE, text=True)
assert "ready" in server.stdout.readline()
words = "the weather in Paris is fine today and we went to see the old bridge over the river before lunch , then home again".split()


def spent():
    kids = Path(f"/proc/{server.pid}/task/{server.pid}/children").read_text().split()
    return [int(x) for x in Path(f"/proc/{(kids or [server.pid])[0]}/schedstat").read_text().split()[:2]]


def http(text, most, stream=True):
    body = json.dumps({"messages": [{"role": "user", "content": text}], "max_tokens": most, "stream": stream}).encode()
    return b"POST /v1/chat/completions HTTP/1.1\r\nHost: a\r\nContent-Length: %d\r\n\r\n" % len(body) + body


def drain(s):
    try:
        while s.recv(65536):
            pass
    except OSError:
        pass


r = random.Random(1)
letters = "abcdefghijklmnopqrstuvwxyz"


def prompt(kind, size):
    if kind == "few":
        return f"{r.random()} " + " ".join(r.choice(words) for _ in range(size))
    if kind == "varied":
        return " ".join("".join(r.choice(letters) for _ in range(r.randint(2, 7))) for _ in range(size // 3))
    q = random.Random(7)
    return " ".join(q.choice(words) for _ in range(size)) + f" {r.random()}"


print(f"== {name}")
print("kind     clients  tokens  together   longest time without a call, ms (five bursts)      from the last byte to the first call with a new prompt, ms")
for together in (True, False):
    for size, kind in ((4000, "few"), (4000, "varied"), (4000, "shared"), (8000, "shared")):
        for clients in (16, 48, 64):
            gaps, firsts, used, waits = [], [], [], []
            for _ in range(5):
                running = []
                for i in range(6):
                    s = socket.create_connection(("127.0.0.1", port))
                    s.sendall(http(f"{r.random()} stream", 3000))
                    running.append(s)
                    threading.Thread(target=drain, args=(s,), daemon=True).start()
                time.sleep(0.25)
                raws = [http(prompt(kind, size), 2) for _ in range(clients)]
                new = []
                for raw in raws:
                    s = socket.create_connection(("127.0.0.1", port))
                    if together:
                        s.sendall(raw[:-1])
                    new.append(s)
                time.sleep(0.15)
                before = spent()
                at = time.monotonic()
                for s, raw in zip(new, raws):
                    s.sendall(raw[-1:] if together else raw)
                for s in new:
                    threading.Thread(target=drain, args=(s,), daemon=True).start()
                time.sleep(0.45)
                after = spent()
                used.append((after[0] - before[0]) / 1e6)
                waits.append((after[1] - before[1]) / 1e6)
                calls = [json.loads(l) for l in log.read_text().splitlines()]
                seen = sorted(c for c in calls if at - 0.05 <= c[0] <= at + 0.42)
                gaps.append(1000 * max(max(0, b[0] - a[1]) for a, b in zip(seen, seen[1:])))
                firsts.append(1000 * min([c[0] - at for c in seen if c[0] >= at and c[2] > 60] or [9.999]))
                for s in running + new:
                    s.close()
                time.sleep(0.1)
                log.write_text("")
            print(f"{kind:8} {clients:7} {size:7}  {str(together):8}   {' '.join(f'{g:6.1f}' for g in gaps)}     {' '.join(f'{f:7.1f}' for f in firsts)}   ran {max(used):.0f} waited {max(waits):.0f}", flush=True)
server.send_signal(signal.SIGINT)
print("exit", server.wait(60))
