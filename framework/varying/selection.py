from dataclasses import dataclass

from .forms import arguments, is_number, is_open_name, part_of, put_at, short, short_name, subterms, swap, write


@dataclass
class Hole:
    name: str
    sort: object
    today: object
    step: int
    path: tuple
    when: tuple
    spelled: object = None

    @property
    def is_number(self):
        return self.sort == "Nat"


@dataclass
class Piece:
    term: object
    spelled: object
    when: tuple


@dataclass
class OpenPlace:
    given: str
    name: str
    sort: object


class Selection:
    def __init__(self, steps, library, engine=None):
        self.steps, self.library = steps, library
        self.holes, self.pieces, self.left_open = [], [], []
        self.parts = [part_of(term) for whole in self.engines(engine) for term in self.used(whole)]
        self.bodies = {at: self.body(at, step)
                       for at, step in enumerate(steps) if step[0] in ("name", "bind")}
        self.by_name = {hole.name: hole for hole in self.holes}
        self.template = [line for at in range(len(steps)) for line in self.step_lines(at)]

    def engines(self, engine):
        return [engine] if engine else [step[-1] for step in self.steps if step[0] in ("name", "bind")]

    def body(self, at, step):
        return self.walk(step[-1], at, (len(step) - 1,), None, "")

    def used(self, term):
        yield term
        for part in arguments(term):
            yield from self.used(part)

    def walk(self, term, step, path, when, place, row=()):
        part, signature = part_of(term), self.library.takes(term) if arguments(term) else None
        if not signature:
            return term
        joins = self.library.only_joins(part)
        row = row or self.row(term, part) if joins else ()
        spelled = [part]
        for at, (word, sort, today) in enumerate(zip(signature.names, signature.sorts, arguments(term)), 1):
            before = f"{place}/" if self.parts.count(part) > 1 and place else ""
            name = f"{before}{short(part)}.{word}"
            if joins and part_of(today) != part:
                name = f"{short(part)}[{self.label(today, row)}]"
            here = step, (*path, at)
            if is_open_name(today):
                self.left_open.append(OpenPlace(today, name, sort))
            if sort == "Nat":
                spelled.append(self.open(name, sort, today, here, when) if is_number(today) else today)
            elif any(word == "component.Component" for word in subterms(sort)):
                spelled.append(self.walk(today, *here, when, ""))
            elif joins and part_of(today) == part:
                spelled.append(self.walk(today, *here, when, place, row))
            elif part_of(today):
                spelled.append(self.open(name, sort, today, here, when))
            else:
                spelled.append(today)
        self.pieces.append(Piece(term, tuple(spelled), when))
        return tuple(spelled)

    def open(self, name, sort, today, here, when):
        hole = Hole(name, sort, today, *here, when, today)
        self.holes.append(hole)
        if not hole.is_number:
            self.pieces.append(Piece(today, "{" + name + "}", when))
            hole.spelled = self.walk(today, *here, (name, short_name(today)), name)
        return "{" + name + "}"

    def row(self, term, part):
        if part_of(term) != part:
            return [short_name(term)]
        return [name for inner in arguments(term) for name in self.row(inner, part)]

    def label(self, term, row):
        inner = arguments(term)[0] if arguments(term) else ""
        several = row.count(short_name(term)) > 1 and part_of(inner)
        return f"{short_name(term)}({short_name(inner)})" if several else short_name(term)

    def step_lines(self, at):
        step = self.steps[at]
        if at in self.bodies:
            return [((*step[:-1], self.bodies[at]), None)]
        carries_steps = ("own",) in step and step[-1] != ("own",)
        inside = list(subterms(step))
        usable = [piece for piece in self.pieces if piece.term in inside and not (carries_steps and piece.when)]
        if not usable:
            return [(step, None)]
        largest = max(usable, key=lambda piece: len(write(piece.term))).term
        same = {}
        for piece in self.pieces:
            if piece.term == largest:
                same.setdefault(piece.spelled, piece.when)
        whole = {spelled: when for spelled, when in same.items() if isinstance(spelled, str)}
        return [(swap(step, largest, spelled), when) for spelled, when in (whole or same).items()]

    def with_open(self, hole):
        return put_at(self.steps[hole.step], hole.path, "here")

    def counts(self, when, changed, keeps_today):
        while when:
            place = when[0]
            if place == changed and not keeps_today:
                return False
            when = self.by_name[place].when
        return True

    def filled(self, term, changed, new):
        if not isinstance(term, str):
            return tuple(self.filled(part, changed, new) for part in term)
        if not term.startswith("{"):
            return term
        name = term[1:-1]
        return new if name == changed else self.filled(self.by_name[name].spelled, changed, new)

    def log_with(self, place, choice):
        return ("log", *(self.filled(step, place, choice.term) for step, when in self.template
                         if self.counts(when, place, choice.keeps_today)))
