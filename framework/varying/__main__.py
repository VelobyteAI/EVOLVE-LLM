import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .built_for import FIRST, engine_of
from .document import Json
from .domains import Domains
from .evolve import ROOT, Evolve
from .library import Library
from .opened import names_opened
from .session import Session

TODAY = FIRST / "conversing-log"


def main():
    if len(sys.argv) > 2:
        raise SystemExit("domains [LOG]     PROBLEM=NAME DEPTH=40 CLOCK=300")
    log = Path(sys.argv[1] if len(sys.argv) > 1 else TODAY).resolve()
    engine = engine_of(log, os.environ.get("PROBLEM"))
    os.environ.update(EVOLVE_SDK_DIR=os.path.realpath(os.environ["RATTLE_SDK"]), EVOLVE_HOST=str(ROOT), LC_ALL="C.UTF-8")
    with tempfile.TemporaryDirectory() as work:
        evolve, library = Evolve(Path(work), int(os.environ.get("CLOCK", 300))), Library()
        shown = str(log.relative_to(ROOT)) if log.is_relative_to(ROOT) else str(log)
        try:
            session = Session(evolve, library, engine, engine.problem, int(os.environ.get("DEPTH", 40)))
            print(Json(Domains(session, library, evolve), shown, names_opened(session)).text())
        except subprocess.TimeoutExpired:
            raise SystemExit("EVOLVE did not answer in time")


if __name__ == "__main__":
    main()
