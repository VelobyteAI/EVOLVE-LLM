import json
import socket
import sys
import tempfile
import threading
from array import array
from os.path import abspath, dirname

sys.path.insert(0, f"{dirname(abspath(__file__))}/../process")
import serve

serve.signal.setitimer = lambda *_: None
FILE = """
MENU = {"seed": {"form": "number", "state": "same"}}
opened = []


def needs_menu(config):
    return "planted" if config.get("needs") else None


def open(config, limits, budget):
    opened.append(config)
    return lambda mode, moves, rows: [[7] * want for *_, want, _ in rows], 1
"""


def worker(model, config):
    ours, theirs = socket.socketpair()
    said, raised = json.dumps(config).encode(), []

    def run():
        try:
            serve.session(serve.Line(theirs), model)
        except serve.Gone:
            pass
        except Exception as error:
            raised.append(error)
            serve.Line(theirs).reply(1)

    thread = threading.Thread(target=run)
    thread.start()
    ours.sendall(array("I", [2, 16, 100, len(said)]).tobytes() + said)
    line = serve.Line(ours)
    status, size = line.words(2)
    words = line.words(size).tolist()
    ours.close()
    thread.join(10)
    return status or bool(words[7]), raised


with tempfile.NamedTemporaryFile("w", suffix=".py") as file:
    file.write(FILE)
    file.flush()
    for needs in (False, True):
        model = serve.Model(file.name, 1)
        for menu in (False, True, False, True):
            told, raised = worker(model, {"needs": needs, "menu": menu})
            if needs and not menu:
                assert told == 1 and isinstance(raised[0], serve.Refused) and "planted" in str(raised[0]), f"a callable that needs its menu opens without it: {told} {raised}"
            else:
                assert not raised and told is menu, f"with menu {menu} the worker is told {told}, {raised}"
        assert len(model.module.opened) == 1, "a refused worker opens the model, or a later one opens it again"
print("ok   a callable that needs its menu refuses a worker without it, and only that one")
