import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .document import Json
from .domains import Domains
from .evolve import ROOT, Evolve
from .handed import OpenEngine, handed_over
from .handed_numbers import handed_document
from .library import Library
from .session import Session

FIRST = ROOT / "framework/first"
TODAY = FIRST / "conversing-log"


def problem_for(log):
    beside = log.parent / "problem"
    if log.name.endswith("-log"):
        name = log.name.removesuffix("-log")
    else:
        name = beside.read_text().strip() if beside.is_file() else "welcoming"
    name = os.environ.get("PROBLEM", name)
    found = [path for path in (Path(name), FIRST / name) if path.is_file()]
    if not found:
        raise SystemExit(f"PROBLEM has to name what {log} is built for")
    return found[0].resolve()


def left_open(session):
    engine = next(step[-1] for step in session.steps if step[0] == "bind")
    names = set()
    for log in FIRST.glob("*-log"):
        problem = FIRST / log.name.removesuffix("-log")
        if problem.is_file():
            open_engine = OpenEngine(problem, log)
            if open_engine.inputs and open_engine.numbers_of(engine):
                names.update(open_engine.names())
    return names


def main():
    only_handed, given = sys.argv[1:2] == ["--handed"], [word for word in sys.argv[1:] if word != "--handed"]
    if len(given) > 1:
        raise SystemExit("domains [--handed] [LOG]     PROBLEM=NAME DEPTH=40 CLOCK=300")
    log = Path(given[0] if given else TODAY).resolve()
    problem = problem_for(log)
    if only_handed:
        for name in handed_over(problem, log):
            print(name)
        return
    os.environ.update(EVOLVE_SDK_DIR=os.path.realpath(os.environ["RATTLE_SDK"]), EVOLVE_HOST=str(ROOT), LC_ALL="C.UTF-8")
    with tempfile.TemporaryDirectory() as work:
        evolve, library = Evolve(Path(work), int(os.environ.get("CLOCK", 300))), Library()
        shown = str(log.relative_to(ROOT)) if log.is_relative_to(ROOT) else str(log)
        try:
            depth, engine = int(os.environ.get("DEPTH", 40)), OpenEngine(problem, log)
            if engine.inputs:
                today = Session(evolve, library, TODAY, FIRST / TODAY.name.removesuffix("-log"), depth)
                print(handed_document(engine, today, shown))
            else:
                session = Session(evolve, library, log, problem, depth)
                print(Json(Domains(session, library, evolve), shown, left_open(session)).text())
        except subprocess.TimeoutExpired:
            raise SystemExit("EVOLVE did not answer in time")


if __name__ == "__main__":
    main()
