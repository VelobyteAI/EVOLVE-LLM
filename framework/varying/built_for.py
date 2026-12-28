import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .evolve import ROOT
from .forms import read_forms, swap, write
from .halves import BACK, FRONT, Halves
from .library import Library

FIRST = ROOT / "framework/first"
PROMISES = ROOT / "contract/promises"


def problem_for(log, given=None):
    beside, folder = log.parent / "problem", log.parent.name
    if given and Path(given).is_file():
        return Path(given).resolve()
    if given:
        name = given
    elif log.name.endswith("-log"):
        name = log.name.removesuffix("-log")
    elif beside.is_file():
        name = beside.read_text().strip()
    elif (PROMISES / folder).is_file():
        name = folder
    else:
        raise SystemExit(f"nothing says which problem {log} is built for: the file {beside} is missing, which names one of contract/promises in one line")
    if not (PROMISES / name).is_file():
        raise SystemExit(f"{log} is built for the problem {name}, and there is no contract/promises/{name}")
    return PROMISES / name


@dataclass
class Engine:
    problem: Path
    text: str
    made_of: list = field(default_factory=list)
    words: str = ""

    def read_text(self):
        return self.text

    def __str__(self):
        return self.words


def engine_of(path, given=None):
    folder = path if path.is_dir() else path.parent
    said = [name for name in (FRONT, BACK) if (folder / name).exists()]
    if (path == folder or path.name in ("log", FRONT, BACK)) and said and (folder / "log").exists():
        raise SystemExit(f"{folder} holds a log and a {said[0]}: a log says the whole engine, a {said[0]} takes the rest from the problem's own log, so one of them has to go")
    if path == folder:
        path = folder / (said[0] if said else "log")
    problem = problem_for(path, given)
    if path.name not in (FRONT, BACK):
        return Engine(problem, path.read_text(), words=str(path))
    own = FIRST / f"{problem.name}-log"
    if not own.is_file():
        raise SystemExit(f"{path} takes the rest from {own}, and that file is missing")
    steps = read_forms(own.read_text())[0][1:]
    for name in said:
        steps = joined(steps, folder / name, own, problem)
    text = "(log\n" + "\n".join(f"  {write(step)}" for step in steps) + ")\n"
    return Engine(problem, text, [own, *(folder / name for name in said)], f"{' and '.join(str(folder / name) for name in said)} with the rest of {own}")


def joined(own, path, log, problem):
    kind = path.name
    forms = read_forms(path.read_text())
    if len(forms) != 1 or len(forms[0]) < 2 or forms[0][0] != kind or any(step[0] not in ("name", "state") for step in forms[0][1:-1]):
        raise SystemExit(f"{path} has to be one ({kind} STEPS PART), where the steps are name or state and the part is the {kind} itself")
    *steps, part = forms[0][1:]
    here = next(at for at, step in enumerate(own) if step[0] == "bind")
    *bind, engine = own[here]
    halves = Halves(Library(), problem)
    place = halves.front_at(engine) if kind == FRONT else halves.back_at(engine)
    if place is None:
        raise SystemExit(f"{log} does not join a front and a back")
    today, after = engine[place], own[here + 1:]
    if kind == FRONT:
        found = list(ways_to(part, FRONT))
        if len(found) != 1:
            raise SystemExit(f"{path} has to name the problem's own front once, by the word {FRONT}, and names it {len(found)} times")
        before = way(engine, place)
        after = [moved(step, before, before + found[0]) for step in after]
        part, said = swap(part, FRONT, today), [swap(step, FRONT, today) for step in steps]
    else:
        said = [swap(step, BACK, part) for step in steps]
    return [*dict.fromkeys([*own[:here], *said]), (*bind, (*engine[:place], part, *engine[place + 1:])), *after]


def way(term, at):
    return "0" * (len(term) - 1 - at) + "1"


def ways_to(term, word):
    if term == word:
        yield ""
    elif not isinstance(term, str):
        for at, part in enumerate(term[1:], 1):
            yield from (way(term, at) + rest for rest in ways_to(part, word))


def moved(step, before, now):
    if isinstance(step, str):
        return step
    if len(step) == 2 and step[0] == "yield" and step[1].startswith(before):
        return "yield", now + step[1][len(before):]
    return tuple(moved(part, before, now) for part in step)


def main():
    path, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    given = os.environ.get("PROBLEM")
    engine = engine_of(path, None if given == "opened" else given)
    (out / "made_from").write_text(engine.text)
    (out / "made_of").write_text("".join(f"{os.path.relpath(one, ROOT)}\n" for one in engine.made_of))
    print(engine.problem.name)


if __name__ == "__main__":
    main()
