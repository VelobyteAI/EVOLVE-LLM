import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from .evolve import ROOT, warn
from .handed import OpenEngine

ABOUT = "guard.json"
CHECKED = {"worker": "offline.verdict", "guard": "guard.run", "problem": "problem", "log": "log"}


def git(*words):
    return subprocess.run(["git", "-C", ROOT, *words], check=True, text=True, stdout=subprocess.PIPE).stdout


def as_committed(paths):
    lines = git("ls-tree", "HEAD", *paths).splitlines()
    return {path: about.split()[2] for about, path in (line.split("\t") for line in lines)}


def checksum(path):
    return sha256(path.read_bytes()).hexdigest() if path.is_file() else None


class Standing:
    def __init__(self, folder):
        self.folder = folder
        self.about = json.loads((folder / ABOUT).read_text())

    def fault(self):
        for what, name in CHECKED.items():
            if checksum(self.folder / name) != self.about.get(what):
                return f"its {name} is not the one it was made with"
        made = self.about["rests_on"]
        now = as_committed(made) if isinstance(made, dict) else {}
        changed = [path for path in made if made[path] != now.get(path)] if isinstance(made, dict) else ["it does not say on what"]
        return "it rests on what this commit has otherwise: " + ", ".join(changed) if changed else None

    def numbers_for(self, candidate):
        numbers = candidate.numbers_for(OpenEngine(self.folder / "problem", self.folder / "log"))
        return numbers if numbers and all(self.takes(name, value) for name, value in numbers.items()) else None

    def takes(self, name, value):
        least, most = self.about["ranges"].get(name, (0, value))
        return least <= value <= most


class Shelf:
    def __init__(self, place):
        self.place = place
        self.alone = (place / ABOUT).is_file()
        folders = [place] if self.alone else sorted({path.parent for name in (ABOUT, CHECKED["worker"]) for path in place.glob(f"*/{name}")})
        self.workers = list(filter(None, map(self.usable, folders)))
        if not self.alone and not self.workers:
            warn(f"no standing worker in {place} can be used")

    def usable(self, folder):
        try:
            standing = Standing(folder)
            fault = standing.fault()
        except (ValueError, KeyError, OSError) as wrong:
            standing, fault = None, f"{ABOUT} can't be read: {wrong}"
        if fault and self.alone:
            raise SystemExit(f"the worker in {folder} can't be used: {fault}")
        if fault:
            warn(f"passed over the worker in {folder}: {fault}")
            return None
        return standing

    def for_candidate(self, candidate):
        found = [(standing, numbers) for standing in self.workers for numbers in [standing.numbers_for(candidate)] if numbers]
        if len(found) > 1:
            warn("the same engine stands more than once: " + ", ".join(str(standing.folder) for standing, _ in found) + "; the first is taken")
        return found[0] if found else None


def describe(folder, paths):
    made = as_committed(paths)
    missing = sorted(set(paths) - set(made))
    if missing:
        raise SystemExit("not in this commit: " + ", ".join(missing))
    if git("status", "--porcelain", "--untracked-files=all", "--", *paths):
        raise SystemExit("what a standing worker rests on has to be committed first")
    numbers = json.loads((folder / "numbers.json").read_text())
    about = {"numbers": numbers["numbers"], "ranges": numbers.get("ranges", {}), "rests_on": made}
    about |= {what: checksum(folder / name) for what, name in CHECKED.items()}
    if numbers["worker"] != about["worker"]:
        raise SystemExit("numbers.json belongs to another worker")
    (folder / ABOUT).write_text(json.dumps(about, indent=1) + "\n")


if __name__ == "__main__":
    describe(Path(sys.argv[1]), sorted(set(sys.argv[2:])))
