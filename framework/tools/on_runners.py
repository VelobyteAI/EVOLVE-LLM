#!/usr/bin/env python3
"""on_runners.py --store DIR < ASKED   has GitHub's runners prove and build one engine, and lets the guard play it here

In: one JSON object with `commit`, `problem` and `log`, and with `checkout` if another folder than this one holds the commit, such as an older version that is installed. Out: one JSON object with the worker, or with the stage that refused it and why.
The runners and all they write are public. What reaches them is one commit on a public one: the new packages of the commit that is asked for, each of them whole, and the engine with the library's own first numbers. Nothing else of that commit leaves this machine, nor any commit behind it. The real numbers stay here: the worker they build takes any, and the guard plays it here with the real ones. An engine whose numbers can't be left out, or with a new package that lists numbers, is refused as `numbers`, unless --publish-numbers says that they may be read by anybody.
`numbers` is what to hand to the worker at its start, and the same for one engine however it was asked for. If the engine was found in a menu of parts, some of them pick parts, and `parts` says which part stands at each place then. `proved` says for which numbers the promise is proved, with `closed` for those that stay as they are and why, and `guard.for` for which it was only played.
With --only-here an engine that the store doesn't hold is refused as `here`, and nothing leaves this machine. Without it, a line on standard error says what is pushed and where, before it is.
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
import tomllib

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "framework"))
from varying.forms import is_number, read_forms, subterms, write
from varying.library import Library
from varying.plain import HasNoPlain, Plain

CHECKOUT = ROOT
GUARD = "framework/first/guard"
DRAWS = 1, 2, 3
WORKFLOW = "asked"
JOB = f".github/workflows/{WORKFLOW}.yml"
PROBLEMS, LIBRARY = "contract/promises/", "library/engine/"
RESTS_ON = ("contract", "library", "framework", "evolve")
NOBODY = {f"GIT_{who}_{what}": said for who in ("AUTHOR", "COMMITTER") for what, said in (("NAME", "on_runners"), ("EMAIL", "on_runners@localhost"))} | {"TZ": "UTC"}
PUBLISH, ONLY_HERE = "--publish-numbers", "--only-here"
PUBLIC = "main"
STEPS = {"log", "bind", "state", "pick", "name", "derive", "rewrite"}
LONGEST = 2000


class Refused(Exception):
    def __init__(self, stage, why):
        super().__init__(why)
        self.stage = stage


def git(*words, **options):
    done = subprocess.run(["git", "-C", str(CHECKOUT), *words], capture_output=True, text=True, **options)
    if done.returncode:
        raise RuntimeError(f"git {words[0]}: {done.stderr.strip()}")
    return done.stdout.strip()


def holds(name):
    return subprocess.run(["git", "-C", str(CHECKOUT), "cat-file", "-e", name], capture_output=True).returncode == 0


def gh(*words):
    return subprocess.run(["gh", *words], cwd=CHECKOUT, capture_output=True, text=True)


def packages_of(commit):
    """The packages of a commit, each with the blob that says what it holds"""
    found = {}
    for line in git("ls-tree", "-r", commit, LIBRARY).splitlines():
        about, path = line.split("\t")
        mode, _, blob = about.split()
        if mode == "100644" and (named := re.fullmatch(LIBRARY + r"([a-z0-9_]+)/package\.evolve", path)):
            found[named[1]] = blob
    return found


def laid_out(commit, folder):
    """The library of a commit, of which only what its packages say is read, and nothing is run"""
    held = packages_of(commit)
    said = subprocess.run(["git", "-C", str(CHECKOUT), "cat-file", "--batch"], input="\n".join(held.values()).encode(), capture_output=True, check=True).stdout
    for package in held:
        about, _, said = said.partition(b"\n")
        size = int(about.split()[2])
        Path(folder, package).mkdir()
        Path(folder, package, "package.evolve").write_bytes(said[:size])
        said = said[size + 1:]
    return Library([Path(folder)])


def words(form):
    return {term for term in subterms(form) if isinstance(term, str)}


def unknown(log, problem, library):
    """The words of a log that are no number and that neither its form, its problem nor the library has"""
    left = {word for word in words(log) if not is_number(word)} - STEPS - words(read_forms(problem))
    for package in {word.partition(".")[0] for word in left if "." in word}:
        left -= {f"{package}.{word}" for word in words(library.entries(package))}
    for package in library.names() if left else ():
        left -= words(library.entries(package))
    return sorted(left)


def refused(stage, why, seconds):
    return dict(refused=dict(stage=stage, why=why), seconds=seconds)


def shared_by(base, commit):
    """The last commit that both have behind them, which is the one that packages were added to"""
    found = subprocess.run(["git", "-C", str(CHECKOUT), "merge-base", base, commit], capture_output=True, text=True)
    return found.stdout.strip() or None


def objection(commit, problem, log, base):
    if not holds(f"{commit}^{{commit}}"):
        return f"There is no commit {commit} in {CHECKOUT}."
    if not (ground := shared_by(base, commit)):
        return f"The commit has nothing in common with {base}."
    for path in (problem, JOB):
        if not holds(f"{ground}:{path}"):
            return f"There is no {path} in {ground}, on which the commit rests. Merge {PUBLIC} into it if that has one."
    here = set(git("ls-tree", "--name-only", ground, LIBRARY).splitlines())
    new = {LIBRARY + package for package in packages_of(commit)} - here
    for path in git("diff", "--name-only", "--no-renames", ground, commit, "--", *RESTS_ON, "evolve.host").splitlines():
        if "/".join(path.split("/")[:3]) not in new:
            return f"The commit changes {path}, on which other engines rest. Write packages of your own beside those in {LIBRARY}."
    if log.count("(") != log.count(")"):
        return f"The brackets of the log don't match: {log.count('(')} open and {log.count(')')} close."
    said = read_forms(log)
    if len(said) != 1 or said[0][:1] != ("log",) or any(isinstance(step, str) for step in said[0][1:]):
        return "The log is not one form like (log (bind engine TERM))."
    return None


def is_public(commit):
    """Whether origin's main has this commit behind it. Origin is asked, since a checkout may hold no history"""
    with tempfile.TemporaryDirectory() as folder:
        def there(*words):
            return subprocess.run(["git", "-C", folder, *words], capture_output=True, text=True)
        there("init", "--quiet", "--bare")
        fetched = there("fetch", "--quiet", "--no-tags", "--filter=tree:0", git("remote", "get-url", "origin"), PUBLIC)
        if fetched.returncode:
            raise RuntimeError(f"Whether {commit} is public could not be found out: {fetched.stderr.strip()}")
        behind = there("rev-list", "FETCH_HEAD").stdout.split()
        return commit in behind


def announced(asked):
    """What whoever has an engine built must know before anything is pushed"""
    numbers = "with the numbers in its log" if asked.numbers_shown else "with the library's first numbers in place of yours"
    packages = f" and every file of your packages {', '.join(asked.new)}" if asked.new else ""
    return (f"This engine is not in the store, so it is pushed to {git('remote', 'get-url', '--push', 'origin')} for its runners to build. "
            f"Whoever can see that repository can read its parts {numbers}{packages}, also after the branch is gone. With {ONLY_HERE} nothing is pushed.")


def push(asked, files, branch):
    """One commit on the public one: the new packages and what is asked, and nothing else of the commit that is asked for or of those behind it"""
    if not is_public(asked.ground):
        raise Refused("commit", f"{asked.ground}, on which the commit rests, is not on origin's {PUBLIC}, so it would be published with everything behind it. "
                                f"If only your own packages were added since {PUBLIC}, use --base origin/{PUBLIC}.")
    with tempfile.TemporaryDirectory() as folder:
        index = dict(os.environ, GIT_INDEX_FILE=f"{folder}/index")
        print(announced(asked), file=sys.stderr, flush=True)
        git("read-tree", asked.ground, env=index)
        for package in asked.new:
            git("read-tree", f"--prefix={LIBRARY}{package}/", f"{asked.commit}:{LIBRARY}{package}", env=index)
        for path, text in files.items():
            git("update-index", "--add", "--cacheinfo", f"100644,{git('hash-object', '-w', '--stdin', input=text)},{path}", env=index)
        pushed = git("commit-tree", git("write-tree", env=index), "-p", asked.ground, "-m", "Asked of the runners, not to be merged", env=os.environ | NOBODY)
    git("push", "--quiet", "origin", f"{pushed}:refs/heads/{branch}")


def forget(branch):
    subprocess.run(["git", "-C", str(CHECKOUT), "push", "--quiet", "origin", "--delete", branch], capture_output=True)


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


def same_but_for_pages(tree, other):
    """Whether two folders differ in nothing but pages, on which no proof and no program rests. The workflows go by the same file"""
    if tree == other:
        return True
    return bool(other) and holds(tree) and not git("diff-tree", "-r", "--name-only", tree, other, "--", (ROOT / "framework/pages").read_text().strip())


def first_error(said, place):
    lines = [line for line in said.read_text(errors="replace").splitlines() if line.strip() and not line.startswith("proved")]
    begins = next((at for at, line in enumerate(lines) if re.search(r"error|refused|unproved|does not accept", line)), max(0, len(lines) - 20))
    where = f"\nAll of it: {place / said.name}"
    return "\n".join(lines[begins:])[:LONGEST - len(where)] + where


def stopped(*_):
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    raise SystemExit(143)


def values(open_term, term, words, picks):
    """The numbers of `term` by the words that stand in their places in `open_term`, or None if the two differ in anything else.
    A part of `open_term` that a word of `picks` chooses among others may stand in `term` alone"""
    if open_term in words:
        return {open_term: int(term)} if is_number(term) else None
    if isinstance(open_term, str):
        return {} if open_term == term else None
    if not isinstance(term, str) and len(open_term) == len(term):
        found = [values(*pair, words, picks) for pair in zip(open_term, term)]
        if None not in found:
            return {word: value for one in found for word, value in one.items()}
    pick = next((word for word in open_term[1:] if word in picks), None)
    for value, part in enumerate(part for part in open_term[1:] if pick and part != pick):
        if (found := values(part, term, words, picks)) is not None:
            return found | {pick: value}
    return None


class Asked:
    """An engine as it is asked for, with the numbers that stand in it"""

    def __init__(self, commit, problem, log, ground, numbers_shown=True):
        self.commit, self.problem, self.log, self.ground, self.numbers_shown = commit, problem, log, ground, numbers_shown
        self.new = sorted(packages_of(commit).keys() - packages_of(ground).keys())
        self.held = [git("rev-parse", f"{commit}:{part}") for part in RESTS_ON]
        self.rests_on = dict(zip(RESTS_ON, self.held))
        self.packages = {name: tree for _, _, tree, name in map(str.split, git("ls-tree", f"{commit}:{LIBRARY}").splitlines())}
        steps = read_forms(log)[0][1:]
        self.engine = next((step[2] for step in steps if step[0] == "bind"), None)
        self.whole = hashlib.sha256(json.dumps([self.held, self.problem, "whole", " ".join(log.split())]).encode()).hexdigest()[:24]

    def with_first_numbers(self, library):
        if listing := [package for package in self.new if library.first_listed(package, is_number)]:
            raise HasNoPlain(f"the new packages {', '.join(listing)} list numbers, and a package of your own is published whole")
        return Asked(self.commit, self.problem, write(Plain(read_forms(self.log)[0][1:], library).log()) + "\n", self.ground, False)

    def files(self, built_in):
        return {"asked/problem": self.problem.removeprefix(PROBLEMS), "asked/log": write(read_forms(self.log)[0]) + "\n"} | ({"asked/built_in": ""} if built_in else {})


class Built:
    """What the runners made of one engine. If its numbers are open, it is every engine of that shape"""

    def __init__(self, folder):
        self.folder, self.told = folder, json.loads((folder / "told.json").read_text())
        self.open = self.told["open"]
        self.about = json.loads((folder / "numbers.json").read_text()) if self.open else {}
        self.ranges, self.places = self.about.get("ranges"), self.about.get("choices", {})

    def matched(self, asked):
        if not self.open:
            return None
        parts = {entry[0]: entry[1:] for entry in read_forms((self.folder / "problem").read_text())[0][1:]}
        term = next(entry[2] for entry in parts["ensure"] if entry[:2] == ("same", "result"))
        names = dict(zip((name for name, sort in parts["inputs"] if sort == "Nat"), self.about["numbers"], strict=True))
        chosen = {name for parts in self.places.values() for part in parts.values() for name in part["picks"]}
        found = values(term, asked.engine, names, {word for word, name in names.items() if name in chosen})
        return found and self.today() | {names[word]: value for word, value in found.items()}

    def today(self):
        return tomllib.loads((self.folder / "opened/today.toml").read_text())["numbers"]

    def numbers_of(self, asked):
        """A number that only parts use which aren't picked has today's value, so that one engine has one set of numbers"""
        found = self.matched(asked)
        if not found:
            return self.today() if self.open else None
        unused = {name for place, parts in self.places.items() for picked in [self.picked(place, found)]
                  for part in parts.values() for name in self.own(part) - self.own(parts[picked])}
        return {name: today if name in unused else found[name] for name, today in self.today().items()}

    def own(self, part):
        return {*part["numbers"], *part["picks"]}

    def picked(self, place, numbers):
        return next(name for name, part in self.places[place].items() if all(numbers[pick] == value for pick, value in part["picks"].items()))

    def parts_of(self, numbers):
        """The part that these numbers pick at each place where there is a choice. A place within a part that isn't picked has none"""
        picked = {place: self.picked(place, numbers) for place in self.places}
        idle = {inner for place, parts in self.places.items() for name, part in parts.items() if name != picked[place] for inner in part["places"]}
        return {place: name for place, name in picked.items() if place not in idle}

    def remember(self, asked):
        """What this engine was made from, so that an engine of another commit can be found in it as long as none of that has changed"""
        used = [line.split()[1] for line in (self.folder / "opened/order").read_text().splitlines()]
        kept = dict(problem=asked.problem, rests_on={part: asked.rests_on[part] for part in RESTS_ON if part != "library"},
                    packages={name: asked.packages[name] for name in used if name in asked.packages})
        (self.folder / "made_in.json").write_text(json.dumps(kept) + "\n")

    def holds(self, asked):
        """Whether this is the engine that was asked for, with other numbers or with other parts picked"""
        made_in = self.folder / "made_in.json"
        if not made_in.exists():
            return False
        kept = json.loads(made_in.read_text())
        same = kept["problem"] == asked.problem and all(asked.rests_on[part] == tree for part, tree in kept["rests_on"].items())
        if not same or not all(same_but_for_pages(tree, asked.packages.get(name)) for name, tree in kept["packages"].items()):
            return False
        return self.matched(asked) is not None

    def proved(self, problem):
        return dict(promise=problem, ranges=self.ranges, closed=self.about.get("closed", {}), built_in=None if self.open else self.why_closed())

    def why_closed(self):
        if self.open:
            return "; ".join(f"{name} stays as it is: {why}" for name, why in self.about.get("closed", {}).items()) or "The worker that was built is another engine"
        why = self.folder / "not_open"
        return first_error(why, self.folder) if why.exists() else "Another engine of this shape could not be opened."

    def refusal(self):
        if self.told["stage"] != "made":
            return self.told["stage"], first_error(self.folder / ("played" if self.told["stage"] == "guard" else "said"), self.folder)


def outside(numbers, ranges):
    return [f"{name} is proved from {ranges[name][0]} to {ranges[name][1]}, and is {value}" for name, value in numbers.items() if not ranges[name][0] <= value <= ranges[name][1]]


def played(folder, numbers):
    with tempfile.TemporaryDirectory() as work:
        said, handed = Path(work, "said"), Path(work, "handed")
        handed.write_text(json.dumps(numbers))
        program = [CHECKOUT / GUARD / "draws", folder / "guard.run", "/dev/null"] if numbers is None else [CHECKOUT / GUARD / "play_open", folder, handed]
        with said.open("w") as out:
            game = subprocess.Popen([*program, *map(str, DRAWS)], stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = game.wait()
        except BaseException:
            os.killpg(game.pid, signal.SIGKILL)
            raise
        judged = subprocess.run([CHECKOUT / GUARD / "judged", said], capture_output=True, text=True)
        lines = said.read_text().splitlines()
    if code or judged.returncode:
        raise RuntimeError("The guard could not play {}: {}".format(folder, "\n".join([judged.stderr.strip(), *lines[-20:]])))
    return dict(json.loads(judged.stdout), figures=[line for line in lines if re.match(r"(draw \d+: )?Number\. ", line)])


def judgement(built, numbers):
    plays = built.folder.with_suffix(".plays")
    plays.mkdir(exist_ok=True)
    kept = plays / f"{hashlib.sha256(json.dumps(numbers).encode()).hexdigest()[:24]}.json"
    with kept.with_suffix(".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if kept.exists():
            return json.loads(kept.read_text()), 0
        began = time.time()
        judged = played(built.folder, numbers)
        kept.with_suffix(".new").write_text(json.dumps(judged) + "\n")
        kept.with_suffix(".new").rename(kept)
        return judged, round(time.time() - began)


def answered(built, asked, spent):
    if refusal := built.refusal():
        stage, why = refusal
        return refused(stage, why if built.folder.name == asked.whole else f"With the library's first numbers in place of its own, this engine is refused.\n{why}"[:LONGEST], spent)
    numbers, proved = built.numbers_of(asked), built.proved(asked.problem)
    if built.open and (wrong := outside(numbers, built.ranges)):
        return refused("prove", "\n".join(wrong), spent)
    judged, took = judgement(built, numbers)
    spent = dict(spent, guard=spent["guard"] + took)
    seen = {"for": numbers, "draws": DRAWS}
    if judged["guard"] != "clean":
        return dict(refused("guard", judged["guard"][:LONGEST], spent), proved=proved, guard=seen)
    guard = dict(verdict="clean", **seen, remarks=judged["remarks"], figures=judged["figures"])
    return dict(worker=str(built.folder), parts=built.parts_of(numbers), numbers=numbers, proved=proved, guard=guard, seconds=spent)


def made_by_runners(asked, built_in, store):
    under_way = store / f"{asked.whole}.run"
    made = Path(tempfile.mkdtemp(dir=store, prefix=".made-"))
    run, branch = under_way.read_text().split() if under_way.exists() else (None, f"{WORKFLOW}/{asked.whole}-{int(time.time())}")
    try:
        if not run:
            push(asked, asked.files(built_in), branch)
            run = begun(branch)
            under_way.write_text(f"{run} {branch}")
        print(f"run {run}", file=sys.stderr, flush=True)
        fetched(run, made)
        for program in "offline.verdict", "guard.run":
            if (made / program).exists():
                (made / program).chmod(0o755)
        made.chmod(0o755)
        engine = Built(made)
        if engine.open:
            engine.remember(asked)
        made.rename(store / asked.whole)
        return store / asked.whole
    except (SystemExit, KeyboardInterrupt):
        if run:
            gh("run", "cancel", run)
        raise
    finally:
        forget(branch)
        under_way.unlink(missing_ok=True)
        shutil.rmtree(made, ignore_errors=True)


def built_once(asked, built_in, store):
    whole = store / asked.whole
    with (store / f"{asked.whole}.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if whole.exists():
            return Built(whole), dict(prove=0, guard=0)
        made = Built(made_by_runners(asked, built_in, store))
        return made, made.told["seconds"]


def built(asked, library, store, publish, only_here):
    """The engine, from what is here, from the runners without its numbers, or with them if they may be published"""
    if place := next((place for place in [store / asked.whole, *(made.parent for made in sorted(store.glob("*/made_in.json")) if Built(made.parent).holds(asked))] if place.exists()), None):
        return Built(place), dict(prove=0, guard=0)
    if only_here:
        raise Refused("here", f"{store} holds no such engine, and with {ONLY_HERE} nobody is asked to build it.")
    try:
        plain = asked.with_first_numbers(library)
    except HasNoPlain as why:
        if publish:
            return built_once(asked, False, store)
        raise
    made, spent = built_once(plain, False, store)
    if made.told["stage"] == "made" and (plain.engine == asked.engine or made.matched(asked) is not None):
        return made, spent
    if publish:
        return built_once(asked, made.told["stage"] == "made" and not made.open, store)
    if made.told["stage"] == "made":
        raise HasNoPlain(made.why_closed())
    return made, spent


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--store", required=True, type=lambda word: Path(word).expanduser().resolve(), help="the folder that keeps the engines")
    parser.add_argument(PUBLISH, action="store_true", help="build an engine whose numbers can't be left out, with its log in public")
    parser.add_argument(ONLY_HERE, action="store_true", help="take an engine that the store holds, and refuse any other instead of asking the runners. Nothing is pushed")
    parser.add_argument("--base", default="HEAD", help=f"a commit whose packages may not be changed, HEAD of the checkout if not given. What it shares with the asked commit has to be on origin's {PUBLIC}")
    options, asked = parser.parse_args(), json.load(sys.stdin)
    global CHECKOUT
    CHECKOUT = Path(asked.get("checkout", ROOT)).resolve()
    commit, problem, log = asked["commit"], asked["problem"], asked["log"].strip() + "\n"
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or not re.fullmatch(PROBLEMS + r"[a-z0-9_-]+", problem):
        raise SystemExit(f"`commit` has to be 40 hex digits and `problem` a path like {PROBLEMS}conversing")
    options.store.mkdir(parents=True, exist_ok=True)
    why = objection(commit, problem, log, options.base)
    if why:
        return print(json.dumps(refused("commit", why, {})))
    signal.signal(signal.SIGTERM, stopped)
    with tempfile.TemporaryDirectory() as folder:
        library = laid_out(commit, folder)
        if strange := unknown(read_forms(log)[0], git("show", f"{commit}:{problem}"), library):
            return print(json.dumps(refused("commit", f"The log has words that the library doesn't know: {', '.join(strange)}. A number is written in digits alone."[:LONGEST], {})))
        asked = Asked(commit, problem, log, shared_by(options.base, commit))
        try:
            engine, spent = built(asked, library, options.store, options.publish_numbers, options.only_here)
        except Refused as why:
            return print(json.dumps(refused(why.stage, str(why), {})))
        except HasNoPlain as why:
            return print(json.dumps(refused("numbers", f"This engine was not built, since that would publish its numbers. Engines are built in public with the library's first numbers in place of yours, and here that can't be done: {why}. Your numbers were not published. If anybody may read them, add {PUBLISH} to the command that builds engines."[:LONGEST], {})))
    print(json.dumps(answered(engine, asked, spent)))


if __name__ == "__main__":
    main()
