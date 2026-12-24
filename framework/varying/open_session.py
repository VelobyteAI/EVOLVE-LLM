from .answers import Answer
from .choices import Number
from .forms import part_of, read_forms, subterms
from .handed import LARGEST_NUMBER
from .selection import Selection
from .session import Session


class OpenSelection(Selection):
    def __init__(self, steps, library, engine):
        self.places = {place.given: place for place in engine.places()}
        super().__init__(steps, library, engine.term)

    def body(self, at, step):
        _, given, term = step
        place = self.places.get(given)
        if place and part_of(term) and "component.Component" not in subterms(place.sort):
            return self.open(place.name, place.sort, term, (at, (2,)), None)
        return super().body(at, step)


class OpenSession(Session):
    def __init__(self, evolve, library, log, problem, depth, engine):
        self.evolve, self.library, self.problem, self.depth = evolve, library, problem, depth
        self.engine = engine
        self.steps = list(read_forms(log.read_text())[0][1:])

    def selection(self):
        return OpenSelection(self.steps, self.library, self.engine)

    def answers_for(self, selection):
        bound = [[step[1:] for step in self.steps if step[0] == "bind"] for _ in selection.holes]
        for binds, hole in zip(bound, selection.holes):
            opened = selection.with_open(hole)
            binds[:] = [opened[1:] if bind[0] == opened[1] else bind for bind in binds]
        for hole, answer in zip(selection.holes, self.evolve.places(self.problem, self.depth, bound)):
            yield hole, Answer(answer[1:], self.inputs())


def handed_numbers(engine, today):
    values = {hole.name: hole.today for hole in today.selection().holes if hole.is_number}
    bind = next(step for step in today.steps if step[0] == "bind")
    today.steps = [step for step in today.steps if step != bind] + [(*bind[:2], engine.with_numbers(values))]
    names, found = dict(zip(engine.names(), engine.inputs)), {}
    for hole, answer in today.answers_for(NumbersOnly(today.steps, today.library, names)):
        offer, _ = answer.about("here")
        offer.values = sorted((value for value in offer.values if int(value) <= LARGEST_NUMBER), key=int)
        if offer.bounds:
            offer.bounds = offer.bounds[0], min(offer.bounds[1], LARGEST_NUMBER)
        found[names[hole.name]] = Number(hole.name, 0, offer, hole.today)
    return {given: found[given] for given in engine.inputs}


class NumbersOnly(Selection):
    def __init__(self, steps, library, names):
        super().__init__(steps, library)
        self.holes = [hole for hole in self.holes if hole.name in names]
