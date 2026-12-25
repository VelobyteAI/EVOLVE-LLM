from pathlib import Path

from .evolve import ROOT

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
