import json, multiprocessing, os, shutil, signal, socket, statistics, subprocess, sys, tempfile, threading, time
from pathlib import Path
root, PORT, MOST = Path(__file__).resolve().parent.parent, 8123, 31940


def wrapped(schema):
    return '{"type":"json_schema","json_schema":{"name":"x","schema":' + schema + "}}"


def nested(depth, bottom):
    head, tail = '{"items":' * depth, "}" * depth
    room = MOST - len(wrapped(head + tail))
    return wrapped(head + bottom(room) + tail)


def text(room):
    return '{"title":"' + "a" * (room - 12) + '"}'


def numbers(room):
    return '{"enum":[' + "0," * ((room - 12) // 2) + "0]}"


def names():
    out, n = [], 0
    while sum(map(len, out)) < 0 or n < 4500:
        out.append('"%s%s":0' % (chr(97 + n // 676 % 26) if n >= 676 else "", chr(97 + n // 26 % 26) + chr(97 + n % 26)))
        n += 1
    whole = wrapped("{" + ",".join(out) + "}")
    while len(whole) > MOST:
        out.pop()
        whole = wrapped("{" + ",".join(out) + "}")
    return whole, len(out)


def ordinary():
    fields = {f"field_{n}": {"type": "object", "properties": {"name": {"type": "string", "maxLength": 20}, "age": {"type": "integer", "minimum": 0}}, "required": ["name", "age"]} for n in range(14)}
    return wrapped(json.dumps({"type": "object", "properties": fields, "required": list(fields)}))


def request(value, most, stream=False):
    body = '{"messages":[{"role":"user","content":"a number"}],"max_tokens":%d,"stream":%s%s}' % (most, str(stream).lower(), ',"response_format":' + value if value else "")
    return b"POST /v1/chat/completions HTTP/1.1\r\nHost: a\r\nContent-Length: %d\r\n\r\n" % len(body) + body.encode()


def ask(raw):
    with socket.create_connection(("127.0.0.1", PORT), timeout=120) as s:
        start = time.perf_counter()
        s.sendall(raw)
        out = b""
        while got := s.recv(65536):
            out += got
        return (time.perf_counter() - start) * 1000, int(out.split()[1]), out


def crowd(raw, count, go, told):
    ready, took = threading.Barrier(count + 1), []

    def one():
        with socket.create_connection(("127.0.0.1", PORT), timeout=300) as s:
            ready.wait()
            s.sendall(raw)
            out = b""
            while got := s.recv(65536):
                out += got
            took.append(int(out.split()[1]))
    threads = [threading.Thread(target=one) for _ in range(count)]
    [t.start() for t in threads]
    go.wait()
    ready.wait()
    start = time.perf_counter()
    [t.join() for t in threads]
    told.put((time.perf_counter() - start, sorted(set(took)), len(took)))


def beside(name, raw, count):
    go, told = multiprocessing.Event(), multiprocessing.Queue()
    helper = multiprocessing.Process(target=crowd, args=(raw, count, go, told)) if count else None
    if helper:
        helper.start()
        time.sleep(1)
    with socket.create_connection(("127.0.0.1", PORT), timeout=300) as s:
        s.sendall(request(None, 1000, True))
        at, seen, sent = [], 0, not helper
        while s.recv(65536):
            at.append(time.perf_counter())
            if not sent and len(at) == 20:
                go.set()
                sent = True
    if not sent:
        sys.exit(f"RESULT BAD the reply came in only {len(at)} pieces")
    gaps = sorted((b - a) * 1000 for a, b in zip(at, at[1:]))
    said = told.get() if helper else None
    if helper:
        helper.join()
    print("RESULT beside %-28s arrivals %d, usual gap %.1f ms, longest three %s ms%s" % (name, len(at), statistics.median(gaps), ["%.0f" % g for g in gaps[-3:]],
          "; the crowd was answered in %.2f s, status %s, %d of them" % said if said else ""), flush=True)


if __name__ == "__main__":
    conf = json.loads(Path(os.environ["SERVE_CONFIG"]).read_text())
    place = Path(tempfile.mkdtemp()) / "image"
    shutil.copytree(sys.argv[1], place)
    (place / "offline.verdict").chmod(0o755)
    config = {"command": ["python3", str(root / "callables/process/serve.py"), str(root / "trial/model.py")]}
    (place / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps(config), "trusted"]))
    conf.update(port=PORT)
    (place / "conf.json").write_text(json.dumps(conf))
    p = subprocess.Popen([root / "serve", place, place / "conf.json"], stdout=subprocess.PIPE, stderr=open(place / "err", "w"), text=True)
    if not any(line.startswith("ready") for line in iter(p.stdout.readline, "")):
        sys.exit("did not start: " + (place / "err").read_text()[-800:])
    print("RESULT cores", os.cpu_count(), "| capacity", conf["capacity"], "context", conf["context"], "max_tokens", conf["max_tokens"], flush=True)
    depth = next(d for d in range(64, 0, -1) if ask(request(nested(d, text), 1))[1] == 200)
    many, count = names()
    short = wrapped('{"type":"integer"}')
    flat = nested(0, text)
    cases = {"a schema of a few words": short, "ordinary, about 2 kB": ordinary(), "flat, one long text": flat, f"{count} short names": many,
             f"{depth} deep, a long text below": nested(depth, text), f"{depth - 1} deep, many numbers below": nested(depth - 1, numbers)}
    for turn in range(2):
        for name, value in cases.items():
            raw, took = request(value, 1), []
            for _ in range(50):
                ms, status, out = ask(raw)
                took.append(ms)
                if status != 200:
                    print("RESULT BAD", name, status, out[-300:])
                    break
            took.sort()
            print("RESULT %-34s %6d bytes: middle %.2f ms, least %.2f, most %.2f" % (name, len(value), statistics.median(took), took[0], took[-1]), flush=True)
    worst = request(nested(depth - 1, numbers), 1)
    beside("nobody", None, 0)
    for turn in range(2):
        beside("100 of a few words", request(short, 1), 100)
        beside("100 flat of 32 kB", request(flat, 1), 100)
        beside("100 deep, long text", request(nested(depth, text), 1), 100)
        beside("100 deep, many numbers", worst, 100)
    p.send_signal(signal.SIGTERM)
    p.wait(60)
