import ast
import os
import signal
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec
from pathlib import Path
from time import monotonic

NAMED = {"tokenizer": "TOKENIZER", "model": "MODEL", "card": "CARD"}
FORM, MOST = 'NEEDS, SECONDS = ("vllm", "tokenizer"), 120', 180


def stated(file):
    for node in ast.parse(file.read_text()).body:
        if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) in ("(NEEDS, SECONDS)", "NEEDS, SECONDS"):
            try:
                needs, seconds = ast.literal_eval(node.value)
            except ValueError:
                break
            if isinstance(needs, tuple) and all(isinstance(need, str) for need in needs) and isinstance(seconds, int) and 0 < seconds <= MOST:
                return needs, seconds
    raise ValueError(f"it has to say what it needs and how long it may take, at most {MOST} seconds, in a line like {FORM}")


def lacks(need):
    if need in NAMED:
        return None if os.environ.get(NAMED[need]) else f"a {need}, named by {NAMED[need]}"
    return None if find_spec(need) else f"the Python module {need}"


def run(file, needs, seconds):
    began = monotonic()
    command = [sys.executable, str(file), *(os.environ[NAMED[need]] for need in needs if need in NAMED)]
    child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True)
    try:
        said, why = child.communicate(timeout=seconds)[0], None
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        said, why = child.communicate()[0], f"it took longer than its {seconds} seconds"
    return why or (f"exit {child.returncode}" if child.returncode else None), said, monotonic() - began


def main():
    root = Path(sys.argv[1] if sys.argv[1:] else Path(__file__).parents[1]).resolve()
    ready, waiting, failed, passed = [], [], [], 0
    files = sorted(root.rglob("*_test.py"))
    for file in files:
        try:
            needs, seconds = stated(file)
        except (ValueError, SyntaxError) as error:
            failed.append(file)
            print(f"FAIL {file.relative_to(root)}: {error}")
            continue
        lacking = [why for need in needs if (why := lacks(need))]
        if lacking:
            waiting.append(f"NOT RUN {file.relative_to(root)} needs {' and '.join(lacking)}")
        else:
            ready.append((file, needs, seconds))

    def told(one, result):
        why, said, took = result
        name = one[0].relative_to(root)
        if why:
            failed.append(one[0])
            print(f"FAIL {name}: {why}\n{said}", flush=True)
        else:
            print(f"ok   {name} passes, {took:.0f} s", flush=True)
        return not why

    beside, alone = ([one for one in ready if ("card" in one[1]) == card] for card in (False, True))
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        passed += sum(told(one, result) for one, result in zip(beside, pool.map(lambda one: run(*one), beside)))
    passed += sum(told(one, run(*one)) for one in alone)
    print(*waiting, sep="\n", end="\n" * bool(waiting))
    last = f"{len(files)} files *_test.py found: {len(ready)} ran, {passed} passed, {len(failed)} FAILED, {len(waiting)} NOT RUN"
    print(last, flush=True)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as file:
            file.write("\n\n".join([f"Callables: {last}", *waiting]) + "\n")
    return bool(failed) or not files


if __name__ == "__main__":
    sys.exit(main())
