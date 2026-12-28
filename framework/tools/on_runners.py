#!/usr/bin/env python3
"""on_runners.py --store DIR < ASKED   has GitHub's runners prove and build one engine and let the guard play it

In: one JSON object with `commit`, `problem` and `log`. Out: one JSON object with the worker, or with the stage that refused it and why.
An exit other than 0 says that this command failed, and nothing about the engine.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = "asked"
JOB = f".github/workflows/{WORKFLOW}.yml"
PROBLEMS, LIBRARY = "contract/promises/", "library/engine/"
RESTS_ON = ("contract", "library", "framework", "evolve")
LONGEST = 2000


def git(*words, **options):
    done = subprocess.run(["git", "-C", str(ROOT), *words], capture_output=True, text=True, **options)
    if done.returncode:
        raise RuntimeError(f"git {words[0]}: {done.stderr.strip()}")
    return done.stdout.strip()


def holds(name):
    return subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", name], capture_output=True).returncode == 0


def gh(*words):
    return subprocess.run(["gh", *words], cwd=ROOT, capture_output=True, text=True)


def refused(stage, why, seconds):
    return dict(refused=dict(stage=stage, why=why), seconds=seconds)


def objection(commit, problem, log, base):
    if not holds(f"{commit}^{{commit}}"):
        return f"There is no commit {commit} in {ROOT}."
    for path in (problem, JOB):
        if not holds(f"{commit}:{path}"):
            return f"The commit holds no {path}. Merge main into it if that has one."
    here = set(git("ls-tree", "--name-only", base, LIBRARY).splitlines())
    for path in git("diff", "--name-only", "--no-renames", f"{base}...{commit}", "--", *RESTS_ON, "evolve.host").splitlines():
        if not path.startswith(LIBRARY) or "/".join(path.split("/")[:3]) in here:
            return f"The commit changes {path}, on which other engines rest. Write packages of your own beside those in {LIBRARY}."
    if log.count("(") != log.count(")"):
        return f"The brackets of the log don't match: {log.count('(')} open and {log.count(')')} close."
    return None


def push(commit, problem, log, branch):
    with tempfile.TemporaryDirectory() as folder:
        index = dict(os.environ, GIT_INDEX_FILE=f"{folder}/index")
        git("read-tree", commit, env=index)
        for path, text in (("asked/problem", problem.removeprefix(PROBLEMS)), ("asked/log", log)):
            git("update-index", "--add", "--cacheinfo", f"100644,{git('hash-object', '-w', '--stdin', input=text)},{path}", env=index)
        pushed = git("commit-tree", git("write-tree", env=index), "-p", commit, "-m", "Asked of the runners, not to be merged")
    git("push", "--quiet", "origin", f"{pushed}:refs/heads/{branch}")


def forget(branch):
    subprocess.run(["git", "-C", str(ROOT), "push", "--quiet", "origin", "--delete", branch], capture_output=True)


def begun(branch):
    for _ in range(60):
        listed = gh("run", "list", "--branch", branch, "--workflow", f"{WORKFLOW}.yml", "--limit", "1", "--json", "databaseId")
        if listed.returncode == 0 and (rows := json.loads(listed.stdout)):
            return str(rows[0]["databaseId"])
        time.sleep(3)
    raise RuntimeError(f"The runners did not begin with {branch}: {listed.stderr.strip()}")


def fetched(run, folder):
    while True:
        gh("run", "watch", run, "--interval", "15")
        seen = gh("run", "view", run, "--json", "status,conclusion,url")
        state = json.loads(seen.stdout) if seen.returncode == 0 else {}
        if state.get("status") == "completed":
            break
        time.sleep(15)
    if gh("run", "download", run, "--name", "made", "--dir", str(folder)).returncode:
        raise RuntimeError(f"The run ended with {state['conclusion']} and without an answer: {state['url']}")


def first_error(made, name, place):
    lines = [line for line in (made / name).read_text(errors="replace").splitlines() if line.strip() and not line.startswith("proved")]
    begins = next((at for at, line in enumerate(lines) if re.search(r"error|refused|unproved|does not accept", line)), max(0, len(lines) - 20))
    where = f"\nAll of it: {place / name}"
    return "\n".join(lines[begins:])[:LONGEST - len(where)] + where


def answered(made, place):
    told = json.loads((made / "told.json").read_text())
    seconds, stage = told["seconds"], told["stage"]
    if stage != "made":
        return refused(stage, first_error(made, "played" if stage == "guard" else "said", place), seconds)
    judged = json.loads((made / "judged").read_text())
    if judged["guard"] != "clean":
        where = f"\nAll of it: {place / 'played'}"
        return refused("guard", judged["guard"][:LONGEST - len(where)] + where, seconds)
    (made / "offline.verdict").chmod(0o755)
    numbers = [line for line in (made / "played").read_text().splitlines() if re.match(r"(draw \d+: )?Number\. ", line)]
    return dict(worker=str(place), numbers=None, guard=dict(verdict="clean", remarks=judged["remarks"], numbers=numbers), seconds=seconds)


def built(commit, problem, log, store):
    held = [git("rev-parse", f"{commit}:{part}") for part in RESTS_ON]
    place = store / hashlib.sha256(json.dumps([held, problem, log.split()]).encode()).hexdigest()[:24]
    answer, under_way = place / "answer.json", store / f"{place.name}.run"
    with (store / f"{place.name}.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if answer.exists():
            return dict(json.loads(answer.read_text()), seconds=dict(prove=0, guard=0))
        if not under_way.exists():
            branch = f"{WORKFLOW}/{place.name}-{int(time.time())}"
            push(commit, problem, log, branch)
            try:
                under_way.write_text(f"{begun(branch)} {branch}")
            except RuntimeError:
                forget(branch)
                raise
        run, branch = under_way.read_text().split()

        def cancelled(*_):
            gh("run", "cancel", run)
            forget(branch)
            under_way.unlink(missing_ok=True)
            os._exit(143)

        signal.signal(signal.SIGTERM, cancelled)
        print(f"run {run}", file=sys.stderr, flush=True)
        made = Path(tempfile.mkdtemp(dir=store, prefix=".made-"))
        try:
            fetched(run, made)
            said = answered(made, place)
            (made / "answer.json").write_text(json.dumps(said) + "\n")
            made.chmod(0o755)
            made.rename(place)
        finally:
            forget(branch)
            under_way.unlink(missing_ok=True)
            shutil.rmtree(made, ignore_errors=True)
        return said


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--store", required=True, type=lambda word: Path(word).expanduser().resolve(), help="the folder that keeps the engines")
    parser.add_argument("--base", default="HEAD", help="the commit whose packages may not be changed, HEAD of this checkout if not given")
    options, asked = parser.parse_args(), json.load(sys.stdin)
    commit, problem, log = asked["commit"], asked["problem"], asked["log"].strip() + "\n"
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or not re.fullmatch(PROBLEMS + r"[a-z0-9_-]+", problem):
        raise SystemExit(f"`commit` has to be 40 hex digits and `problem` a path like {PROBLEMS}conversing")
    options.store.mkdir(parents=True, exist_ok=True)
    why = objection(commit, problem, log, options.base)
    print(json.dumps(refused("commit", why, {}) if why else built(commit, problem, log, options.store)))


if __name__ == "__main__":
    main()
