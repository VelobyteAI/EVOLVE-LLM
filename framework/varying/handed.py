from .forms import read_forms, swap
from .library import Library
from .selection import Selection


def handed_over(problem, log):
    asked = {entry[0]: entry[1:] for entry in read_forms(problem.read_text())[0][1:]}
    numbers = [name for name, sort in asked["inputs"] if sort == "Nat"]
    if not numbers:
        return []
    engine = asked["yield"][0]
    for step in read_forms(log.read_text())[0][1:]:
        if step[0] == "bind":
            engine = swap(engine, step[1], step[2])
    found = Selection([("bind", "engine", engine)], Library()).handed
    names = [[name for given, name in found if given == number] for number in numbers]
    for number, places in zip(numbers, names):
        if len(places) != 1:
            raise SystemExit(f"{number} is handed over and stands in {len(places)} places of the engine: {', '.join(places)}")
    return [name for name, in names]
