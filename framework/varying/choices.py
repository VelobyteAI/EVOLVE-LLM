from dataclasses import dataclass

from .answers import LARGEST, Fit, Offer
from .evolve import warn
from .forms import arguments, is_number, is_open_name, part_of, short, short_name


@dataclass
class Number:
    name: str
    column: int
    offer: Offer
    default: str


@dataclass
class Choice:
    name: str
    term: object
    spelled: object
    keeps_today: bool
    numbers: list
    rows: list


class Choices:
    def __init__(self, hole, answer, selection, library):
        self.hole, self.answer, self.selection, self.library = hole, answer, selection, library
        self.offer, self.seen = answer.about("here")

    def all(self):
        for term in self.offer.finished:
            self.offer.add_fit(Fit(term, {}, {}))
        found = [self.choice(fit) for fit in self.offer.fits if self.brings_something(fit.term)]
        return [choice for choice in found if choice]

    def brings_something(self, term):
        part = part_of(term)
        return part and short(part) != short_name(self.hole.today) and not self.library.only_joins(part)

    def choice(self, fit):
        part, given = part_of(fit.term), arguments(fit.term)
        name = short(part)
        if not given:
            return Choice(name, part, part, False, [], [])
        signature = self.library.takes(fit.term)
        if not signature:
            return warn(f"{name} at {self.hole.name}: its package does not name what it takes")
        rows = [arguments(term) for term in self.offer.finished if part_of(term) == part]
        usual = self.usual_numbers(part, given, signature, rows)
        choice = Choice(name, None, None, False, [], rows)
        term, spelled = [part], [part]
        for column, (word, sort, open_name) in enumerate(zip(signature.names, signature.sorts, given)):
            if not choice.keeps_today and self.is_today(fit, open_name):
                choice.keeps_today = True
                term.append(self.hole.today)
                spelled.append("{here}")
                continue
            value, offer = self.value_for(fit, open_name, sort, rows, column)
            if value is None:
                return warn(f"{name} at {self.hole.name}: nothing to put in for {word}")
            if offer and is_number(value):
                number = self.number(f"{self.hole.name}={name}.{word}", column, offer, usual.get(word), rows)
                choice.numbers.append(number)
                term.append(number.default or value)
                spelled.append("{" + number.name + "}")
            else:
                term.append(value)
                spelled.append(value)
        choice.term, choice.spelled = tuple(term), tuple(spelled)
        return choice

    def is_today(self, fit, name):
        return name in fit.places and self.answer.key(fit.places[name], name) in self.seen

    def usual_numbers(self, part, given, signature, rows):
        usual = self.library.usual_numbers(part)
        known_only_in_rows = rows and all(map(is_number, given))
        if known_only_in_rows and tuple(usual.get(word) for word in signature.names) not in rows:
            return dict(zip(signature.names, rows[0]))
        return usual

    def value_for(self, fit, name, sort, rows, column):
        if is_number(name):
            return name, Offer()
        if not is_open_name(name):
            return name, None
        if name not in fit.places:
            if fit.free.get(name) == "Nat":
                return "0", Offer(bounds=(0, LARGEST))
            return self.answer.inputs.get(fit.free.get(name)), None
        if sort != "Nat":
            return self.part_for(fit, name, sort, rows, column), None
        value = rows[0][column] if rows else self.answer.first_that_fits(fit.places[name], name)
        return value, self.answer.at(fit.places[name], name)

    def part_for(self, fit, name, sort, rows, column):
        if sort != self.hole.sort:
            for other in self.selection.holes:
                if other.sort == sort and other.step == self.hole.step:
                    return other.today
        return rows[0][column] if rows else self.answer.first_that_fits(fit.places[name], name)

    def number(self, name, column, offer, default, rows):
        for row in rows:
            if is_number(row[column]):
                offer.list_value(row[column])
        offer.values.sort(key=int)
        if default is None:
            warn(f"no first value is listed for {name}")
        return Number(name, column, offer, default)
