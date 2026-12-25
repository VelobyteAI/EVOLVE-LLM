import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .evolve import ROOT
from .forms import read_forms, swap, write
from .halves import BACK, Halves
from .library import Library

FIRST = ROOT / "framework/first"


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
    elif (FIRST / folder).is_file():
        name = folder
    else:
        raise SystemExit(f"nothing says which problem {log} is built for: the file {beside} is missing, which names one of framework/first in one line")
    if not (FIRST / name).is_file():
        raise SystemExit(f"{log} is built for the problem {name}, and there is no framework/first/{name}")
    return FIRST / name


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
    if (path == folder or path.name in ("log", BACK)) and all((folder / name).exists() for name in ("log", BACK)):
        raise SystemExit(f"{folder} holds a log and a back: a log says the whole engine, a back takes its front from the problem's own log, so one of them has to go")
    if path == folder:
        path = folder / (BACK if (folder / BACK).exists() else "log")
    problem = problem_for(path, given)
    if path.name != BACK:
        return Engine(problem, path.read_text(), words=str(path))
    front = problem.with_name(f"{problem.name}-log")
    if not front.is_file():
        raise SystemExit(f"{path} takes its front from {front}, and that file is missing")
    return Engine(problem, joined(front, path, problem), [front, path], f"{path} with the front of {front}")


def joined(front, path, problem):
    forms = read_forms(path.read_text())
    if len(forms) != 1 or len(forms[0]) < 2 or forms[0][0] != BACK or any(step[0] not in ("name", "state") for step in forms[0][1:-1]):
        raise SystemExit(f"{path} has to be one (back STEPS PART), where the steps are name or state and the part is the back itself")
    *steps, back = forms[0][1:]
    own = read_forms(front.read_text())[0][1:]
    here = next(at for at, step in enumerate(own) if step[0] == "bind")
    *bind, engine = own[here]
    place = Halves(Library(), problem).back_at(engine)
    if place is None:
        raise SystemExit(f"{front} does not join a front and a back")
    before = dict.fromkeys([*own[:here], *(swap(step, BACK, back) for step in steps)])
    made = [*before, (*bind, (*engine[:place], back, *engine[place + 1:])), *own[here + 1:]]
    return "(log\n" + "\n".join(f"  {write(step)}" for step in made) + ")\n"


def main():
    path, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    given = os.environ.get("PROBLEM")
    engine = engine_of(path, None if given == "opened" else given)
    (out / "made_from").write_text(engine.text)
    (out / "made_of").write_text("".join(f"{os.path.relpath(one, ROOT)}\n" for one in engine.made_of))
    print(engine.problem.name)


if __name__ == "__main__":
    main()
