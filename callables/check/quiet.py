import os
import subprocess
import sys
from os.path import abspath, dirname

here = dirname(abspath(__file__))
CASE = f"""
import sys
from array import array
sys.path.insert(0, {here + '/../process'!r})
import serve

class OutOfMemoryError(RuntimeError):
    pass

def fails(text, *_):
    if way == "memory":
        raise OutOfMemoryError("CUDA out of memory: 12 MiB")
    try:
        raise KeyError(text)
    except KeyError as first:
        error = ValueError("the text is " + text)
        error.add_note("a note on " + text)
        if way == "bare":
            raise error
        raise error from (first if way == "from" else None)

way, place = sys.argv[1:]
said = []
def forward(mode, moves, rows):
    if place == "launch":
        fails("MINE")
    return lambda: fails("MINE")
def refused(*_):
    fails("MINE")
lines = serve.Sequences(forward, (4, 64, 100), 64, lambda raised, words: said.append(raised), (), None, (64, 1, 4, refused) if place == "hold" else None)
lines.step(0, serve.array("I", [1, 1, 0, 3, 0, 1, 7, 8, 9]))
lines.finish()
assert said == [True], said
"""


def says(way, place, **more):
    done = subprocess.run([sys.executable, "-c", CASE, way, place], stderr=subprocess.PIPE, text=True, env={**{name: value for name, value in os.environ.items() if name != "CALLABLE_MESSAGES"}, **more})
    assert done.returncode == 0, done.stderr
    return done.stderr


for place in ("launch", "look", "hold"):
    for way in ("from", "bare", "none"):
        quiet, open_ = says(way, place), says(way, place, CALLABLE_MESSAGES="1")
        assert "MINE" not in quiet and "ValueError, without its message" in quiet and "in fails" in quiet and "serve.py" in quiet, quiet
        assert ("KeyError" in quiet) == (way != "none"), quiet
        assert "ValueError: the text is MINE" in open_, open_
    assert "OutOfMemoryError: CUDA out of memory: 12 MiB" in says("memory", place)
DRAFTER = f"""
import sys
from types import SimpleNamespace as Made
sys.path[:0] = [{here!r}, {here + '/../process'!r}]
import engine
rest = engine.open({{"file": {here + '/../vllm/model.py'!r}, "blocks": 200}}, [4, 64, 1000], 64)[0].__globals__
def draft(*_):
    raise ValueError("the text is MINE")
rest["draft"] = draft
worker = Made(model_runner=None)
assert rest["drafted"](worker, Made(input_batch=Made(req_ids=["1"])), Made(scheduled_new_reqs=[]), *[None] * 6) is None and worker.missing == {{"1"}}
"""
for shown in ("0", "1"):
    done = subprocess.run([sys.executable, "-c", DRAFTER], capture_output=True, text=True, env={**os.environ, "CALLABLE_MESSAGES": shown})
    assert done.returncode == 0 and "the drafter fails" in done.stderr and "in draft" in done.stderr and ("MINE" in done.stderr) == (shown == "1"), done.stderr
print("ok   an error in a call says its kind and its place, but no word of a client")
