from .forms import read_forms, swap
from .library import Library
from .selection import Selection


class OpenEngine:
    def __init__(self, problem, log):
        self.asked = {entry[0]: entry[1:] for entry in read_forms(problem.read_text())[0][1:]}
        self.inputs = [name for name, sort in self.asked["inputs"] if sort == "Nat"]
        self.term = self.asked["yield"][0]
        for step in read_forms(log.read_text())[0][1:]:
            if step[0] == "bind":
                self.term = swap(self.term, step[1], step[2])

    def names(self):
        if not self.inputs:
            return []
        found = Selection([("bind", "engine", self.term)], Library()).handed
        names = [[name for given, name in found if given == number] for number in self.inputs]
        for number, places in zip(self.inputs, names):
            if len(places) != 1:
                raise SystemExit(f"{number} is handed over and stands in {len(places)} places of the engine: {', '.join(places)}")
        return [name for name, in names]

    def numbers_of(self, engine):
        found = self.matched(self.term, engine)
        if found is None:
            return None
        values = dict(found)
        if any(values[name] != value for name, value in found):
            return None
        return {name: int(values[given]) for given, name in zip(self.inputs, self.names())}

    def matched(self, mine, other):
        if isinstance(mine, str):
            if mine in self.inputs:
                return [(mine, other)] if isinstance(other, str) and other.isdigit() else None
            return [] if mine == other else None
        if isinstance(other, str) or len(mine) != len(other):
            return None
        parts = [self.matched(*pair) for pair in zip(mine, other)]
        return None if None in parts else [entry for part in parts for entry in part]


def handed_over(problem, log):
    return OpenEngine(problem, log).names()
