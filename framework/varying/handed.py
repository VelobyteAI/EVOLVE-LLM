import runpy

from .evolve import ROOT
from .forms import read_forms, swap
from .library import Library
from .selection import Selection

LARGEST_NUMBER = runpy.run_path(str(ROOT / "serve"))["LARGEST_NUMBER"]


class OpenEngine:
    def __init__(self, problem, log):
        self.asked = {entry[0]: entry[1:] for entry in read_forms(problem.read_text())[0][1:]}
        self.found = None
        self.inputs = [name for name, sort in self.asked["inputs"] if sort == "Nat"]
        self.term = self.unbound = self.asked["yield"][0]
        for step in read_forms(log.read_text())[0][1:]:
            if step[0] == "bind":
                self.term = swap(self.term, step[1], step[2])

    def names(self):
        if not self.inputs:
            return []
        return [self.place_of(number).name for number in self.inputs]

    def place_of(self, given):
        found = [place for place in self.places() if place.given == given]
        if len(found) != 1:
            names = ", ".join(place.name for place in found)
            raise SystemExit(f"{given} is handed over and stands in {len(found)} places of the engine: {names}")
        return found[0]

    def places(self):
        if self.found is None:
            self.found = Selection([("bind", "engine", self.unbound)], Library(), self.term).left_open
        return self.found

    def with_numbers(self, values):
        term = self.term
        for given, name in zip(self.inputs, self.names()):
            if name not in values:
                raise SystemExit(f"the log of today has no number {name}")
            term = swap(term, given, values[name])
        return term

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
