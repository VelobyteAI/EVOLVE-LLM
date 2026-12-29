#!/usr/bin/env python3
"""Checks how `serve` takes a socket that whoever starts it has opened, and what it asks of an engine that has to keep clients apart, with a made-up worker."""
import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
LENT = 'exec 3<&"$0"; export LISTEN_FDS="${FDS:-1}" LISTEN_PID="${PID:-$$}"; exec "$@"'
CLIENTS, LIMIT_S, SPEAKS_AFTER_S = 20, 30, 0.3
WORKER = """#!/usr/bin/env python3
import json, os, select, socket, sys, time
from pathlib import Path
control, door = socket.socket(fileno=3), socket.socket(fileno=4)
how = Path("how").read_text()
if how == "fails":
    sys.exit(5)
if how == "hangs":
    time.sleep(3600)
kept = [door.getsockopt(*each) for each in ((1, 9), (1, 15), (6, 1), (6, 4), (6, 18))]
Path("seen").write_text(json.dumps([kept, sorted(name for name in os.environ if name.startswith("LISTEN_"))]))
control.send(b"\\1")
control.recv(2)
door.setblocking(False)
silent = []
while control not in (now := select.select([control, door, *silent], [], [])[0]):
    for client in [each for each in now if each is not door]:
        silent.remove(client)
        client.recv(65536)
        client.sendall(b"HTTP/1.1 200 OK\\r\\nContent-Length: %d\\r\\n\\r\\n%s" % (len(how), how.encode()))
        client.close()
    try:
        silent.append(door.accept()[0])
    except BlockingIOError:
        pass
door.shutdown(socket.SHUT_RDWR)
for client in silent:
    client.close()
"""


def holds(what, true, told=""):
    print("ok  " if true else "FAIL", what, "" if true else told, flush=True)
    if not true:
        raise SystemExit(1)


class Place:
    def __init__(self, folder):
        self.folder, self.running = folder, []
        with socket.create_server(("127.0.0.1", 0)) as free:
            self.port = free.getsockname()[1]
        self.config = folder / "config.toml"
        self.config.write_text(f'[clients]\nport = {self.port}\n[model]\nmodel = "none"\nassets = "none"\n')
        for how in ("one", "two", "fails", "hangs"):
            (folder / how).mkdir()
            (folder / how / "how").write_text(how)
            (folder / how / "offline.verdict").write_text(WORKER)
            (folder / how / "offline.verdict").chmod(0o755)

    def door(self, *, kind=socket.SOCK_STREAM, port=None):
        door = socket.socket(type=kind)
        door.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        door.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        door.bind(("127.0.0.1", self.port if port is None else port))
        return door

    def start(self, how, door=None, *after, **told):
        served = [ROOT / "serve", self.folder / how, self.config, *after]
        lent = [] if door is None else ["bash", "-c", LENT, door.fileno()]
        process = subprocess.Popen([*map(str, [*lent, *served])], env={**os.environ, **told}, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   pass_fds=[] if door is None else [door.fileno()])
        self.running.append(process)
        return process

    def ready(self, process):
        said = ""
        for line in process.stdout:
            said += line
            if line.startswith("ready "):
                return True, said
        process.wait()
        return False, said

    def ask(self):
        with urlopen(f"http://127.0.0.1:{self.port}/", timeout=LIMIT_S) as answer:
            return answer.read().decode()

    def asking(self, found):
        def one():
            try:
                found.append(self.ask())
            except OSError as why:
                found.append(repr(why))
        threads = [threading.Thread(target=one) for _ in range(CLIENTS)]
        for thread in threads:
            thread.start()
        return threads

    def seen(self, how):
        return json.loads((self.folder / how / "seen").read_text())

    def stop(self, process):
        process.send_signal(signal.SIGINT)
        process.wait(LIMIT_S)

    def close(self):
        for process in self.running:
            if process.poll() is None:
                process.kill()


def listening(door):
    return bool(door.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN))


def lost_nobody(place, ends):
    old = place.start("one")
    holds("a server opens its own socket", *place.ready(old))
    door, found = place.door(), []
    failing = place.start("hangs" if ends else "fails", door, old.pid)
    old.wait(LIMIT_S)
    waiting = place.asking(found)
    if ends:
        time.sleep(1)
        failing.send_signal(signal.SIGTERM)
    started, said = place.ready(failing)
    how = "is ended during its start" if ends else "doesn't start"
    holds(f"a server that {how} says so, and that clients wait", not started and "listening " in said, said)
    waiting += place.asking(found)
    holds("its socket still listens", listening(door))
    again = place.start("two", door)
    holds("the next one starts on it", *place.ready(again))
    door.close()
    for thread in waiting:
        thread.join()
    holds(f"all {len(waiting)} who waited are answered", found == ["two"] * len(waiting), found)
    place.stop(again)


def heard_late(place):
    old = place.start("one")
    holds("a server that will leave starts", *place.ready(old))
    late = socket.create_connection(("127.0.0.1", place.port), timeout=LIMIT_S)
    door = place.door()
    following = place.start("two", door, old.pid)
    while not (line := following.stdout.readline()).startswith("listening "):
        holds("the next server says that it listens", bool(line))
    time.sleep(SPEAKS_AFTER_S)
    late.sendall(b"GET / HTTP/1.1\r\n\r\n")
    said = late.recv(65536)
    late.close()
    holds("a client that had connected before the change and speaks just after it is answered", said.endswith(b"one"), said)
    holds("and the next server starts", *place.ready(following))
    holds("and answers", place.ask() == "two")
    door.close()
    place.stop(following)


def same_as_its_own(place):
    own, lent = place.seen("one"), place.seen("two")
    holds("a lent socket is set up like its own", own[0] == lent[0], (own, lent))
    holds("the worker isn't told of LISTEN_FDS", not own[1] and not lent[1], (own, lent))


def refused(place):
    for what, door, told, why in (("bound to another port", place.door(port=0), {}, "is bound to"),
                                  ("that isn't one for TCP", place.door(kind=socket.SOCK_DGRAM), {}, "isn't a TCP socket"),
                                  ("that comes with another", place.door(), dict(FDS="2"), "gives 2 sockets")):
        started, said = place.ready(place.start("one", door, **told))
        holds(f"a socket {what} is refused before it listens", not started and why in said and "listening " not in said, said)
        door.close()
    door = place.door(port=0)
    other = place.start("one", door, PID="1")
    holds("a socket meant for another process is left alone", *place.ready(other))
    holds("and it answers on one of its own", place.ask() == "one" and not listening(door))
    place.stop(other)


def kept_apart(place):
    config, promises = place.config.read_text(), place.folder / "one/promises.json"
    worker = hashlib.sha256((place.folder / "one/offline.verdict").read_bytes()).hexdigest()
    usual = place.start("one")
    started, said = place.ready(usual)
    holds("the usual value is said before ready", started and "texts_speed_up_others true\n" in said, said)
    place.stop(usual)
    place.config.write_text(config.replace("[clients]\n", "[clients]\ntexts_speed_up_others = false\n"))
    for what, told in (("that promises nothing", None), ("that promises something else", dict(worker=worker, if_everybody_fits=dict(token_within_calls=2))),
                       ("whose promise is another worker's", dict(worker="another", texts_stay_apart=True))):
        promises.unlink(missing_ok=True)
        if told:
            promises.write_text(json.dumps(told))
        started, said = place.ready(place.start("one"))
        holds(f"an engine {what} doesn't start if texts must stay apart", not started and "doesn't promise to keep" in said and "listening " not in said, said)
    promises.write_text(json.dumps(dict(worker=worker, texts_stay_apart=True)))
    apart = place.start("one")
    started, said = place.ready(apart)
    holds("an engine that promises it starts, and the value is said", started and "texts_speed_up_others false\n" in said, said)
    place.stop(apart)
    promises.unlink()
    place.config.write_text(config)


def recorded(place):
    keeps, has = "(ensure\n (converses_apart.Keeps_labels dialect result))", "(assume (serving.Sound dialect) (label_place.Has_label menu))"
    problem = place.folder / "problem"
    for what, text, wanted in (("that asks for it", f"(problem {has} {keeps})", "true"), ("that doesn't look whether clients can be told apart", f"(problem (assume) {keeps})", "false"),
                               ("that only requires it", f"(problem {has} {keeps.replace('ensure', 'require')} (ensure (conversing.Always_converses result)))", "false")):
        problem.write_text(text)
        said = subprocess.run([ROOT / "framework/first/apart", problem], text=True, capture_output=True, check=True).stdout.strip()
        holds(f"a problem {what} counts as {wanted}", said == wanted, said)


def main():
    with tempfile.TemporaryDirectory() as folder:
        place = Place(Path(folder))
        try:
            for ends in (False, True):
                lost_nobody(place, ends)
            heard_late(place)
            same_as_its_own(place)
            refused(place)
            kept_apart(place)
            recorded(place)
        finally:
            place.close()


if __name__ == "__main__":
    sys.exit(main())
