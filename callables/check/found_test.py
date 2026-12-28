import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

NEEDS, SECONDS = (), 60
FOUND = Path(__file__).with_name("found.py")
SAID = "NEEDS, SECONDS = {}, {}\n"


def found(files, **given):
    with TemporaryDirectory() as folder:
        for name, text in files.items():
            Path(folder, name).parent.mkdir(exist_ok=True)
            Path(folder, name).write_text(text)
        summary = Path(folder, "summary")
        kept = {name: value for name, value in os.environ.items() if name not in ("TOKENIZER", "MODEL", "CARD")}
        done = subprocess.run([sys.executable, FOUND, folder], capture_output=True, text=True, env=kept | {"GITHUB_STEP_SUMMARY": str(summary)} | given)
        lines = done.stdout.splitlines()
        assert lines and lines[-1] in summary.read_text(), done.stdout + done.stderr
        return done.returncode, lines[-1], done.stdout


def ends(files, code, last, *inside, **given):
    got, line, said = found(files, **given)
    assert (got, line.split(": ", 1)[1]) == (code, last) and all(text in said for text in inside), f"exit {got}: {said}"


good = SAID.format("()", 20) + "print('a word')\n"
ends({"a_test.py": good, "deep/b_test.py": good, "other.py": "raise SystemExit(1)\n"}, 0, "2 ran, 2 passed, 0 FAILED, 0 NOT RUN", "ok   deep/b_test.py passes")
print("ok   every file is found, also in folders, and nothing else is run")
for name, text in {"no line": "print(1)\n", "too long": SAID.format("()", 181), "no tuple": SAID.format("'vllm'", 20), "no number": SAID.format("()", "None"), "not plain": SAID.format("tuple(range(0))", 20), "not Python": "def\n"}.items():
    ends({"a_test.py": good, "b_test.py": text}, 1, "1 ran, 1 passed, 1 FAILED, 0 NOT RUN", "FAIL b_test.py")
print("ok   a file that doesn't say what it needs, or wants too long, fails")
ends({"a_test.py": SAID.format("()", 20) + "print('why it fails')\nassert False\n"}, 1, "1 ran, 0 passed, 1 FAILED, 0 NOT RUN", "FAIL a_test.py: exit 1", "why it fails")
ends({}, 1, "0 ran, 0 passed, 0 FAILED, 0 NOT RUN")
print("ok   a test that fails is told with its words, and no test at all is a failure")
began = monotonic()
hangs = SAID.format("()", 1) + "import subprocess, sys\nsubprocess.run([sys.executable, '-c', 'import time; time.sleep(50)'])\n"
ends({"a_test.py": hangs, "b_test.py": hangs}, 1, "2 ran, 0 passed, 2 FAILED, 0 NOT RUN", "longer than its 1 seconds")
assert monotonic() - began < 25, "a test that hangs is not stopped with its children"
print("ok   a test that hangs is stopped with its children")
wants = {"a_test.py": good, "b_test.py": SAID.format("('no_such_module', 'tokenizer')", 20), "c_test.py": SAID.format("('json', 'model', 'card')", 20) + "import sys\nassert sys.argv[1:] == ['here', 'there']\n"}
ends(wants, 0, "1 ran, 1 passed, 0 FAILED, 2 NOT RUN", "NOT RUN b_test.py needs the Python module no_such_module and a tokenizer, named by TOKENIZER", "NOT RUN c_test.py needs a model, named by MODEL and a card, named by CARD")
ends(wants, 0, "2 ran, 2 passed, 0 FAILED, 1 NOT RUN", MODEL="here", CARD="there")
print("ok   what is missing is named, and what is there is handed on")
