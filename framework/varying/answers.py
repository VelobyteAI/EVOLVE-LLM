from dataclasses import dataclass, field

from .evolve import warn
from .forms import arguments, is_number, is_open_name, part_of, subterms, write

LARGEST = 2**64 - 1


def widest(one, other):
    if one is None or other is None:
        return one or other
    return other if other[1] - other[0] > one[1] - one[0] else one


@dataclass
class Fit:
    term: object
    places: dict
    free: dict


@dataclass
class Offer:
    values: list = field(default_factory=list)
    finished: list = field(default_factory=list)
    fits: list = field(default_factory=list)
    bounds: tuple = None

    def list_value(self, value):
        if value not in self.values:
            self.values.append(value)

    def admit(self, low, high):
        if low <= high:
            self.bounds = widest(self.bounds, (low, high))

    def add_fit(self, fit):
        if all(part_of(fit.term) != part_of(known.term) for known in self.fits):
            self.fits.append(fit)


@dataclass
class Place:
    atoms: list
    values: list
    fits: list
    only_name: str


@dataclass
class FitLine:
    chosen: dict
    places: dict
    free: dict
    needs: list


class Answer:
    def __init__(self, said, inputs):
        self.inputs = inputs
        self.places = {form[1]: self.read_place(form[2:]) for form in said if form[0] == "place"}

    def read_place(self, forms):
        lines = [form for form in forms if form[0] in ("values", "fit")]
        fits = [self.read_fit(form[1:]) for form in lines if form[0] == "fit"]
        alone = [next(iter(fit.chosen)) for fit in fits if len(fit.chosen) == 1]
        atoms = [form for form in forms if form not in lines]
        return Place(atoms, [form[1:] for form in lines if form[0] == "values"], fits, alone[-1] if alone else None)

    def read_fit(self, forms):
        line = FitLine({}, {}, {}, [])
        for form in forms:
            if form[0] == "from":
                line.places.update({name: form[-1] for name in form[1:-1]})
            elif form[0] == "any":
                name, *sort = form[1:]
                line.free[name] = sort[0] if sort else None
            elif form[0] == "needs":
                line.needs.append(form[1])
            else:
                line.chosen[form[0]] = form[1]
        return line

    def key(self, number, name):
        return number, self.places[number].only_name or name

    def about(self, name):
        offer, seen = Offer(), set()
        for number, place in self.places.items():
            if any(name in subterms(atom) for atom in place.atoms):
                self.gather(offer, number, name, (0, LARGEST), seen)
        return offer, seen

    def at(self, number, name):
        offer = Offer()
        self.gather(offer, number, name, (0, LARGEST), set())
        return offer

    def gather(self, offer, number, name, bounds, seen):
        if number not in self.places or self.key(number, name) in seen:
            return
        seen.add(self.key(number, name))
        place = self.places[number]
        for term in (term for values in place.values for term in values):
            if is_number(term):
                offer.list_value(term)
            else:
                offer.finished.append(term)
        for line in place.fits:
            chosen = line.chosen.get(self.key(number, name)[1])
            if chosen is not None:
                self.gather_line(offer, line, chosen, bounds, seen)

    def gather_line(self, offer, line, chosen, bounds, seen):
        if is_number(chosen):
            offer.list_value(chosen)
        elif not is_open_name(chosen):
            offer.add_fit(Fit(chosen, line.places, line.free))
        else:
            narrowed = self.narrowed(chosen, line.needs, bounds)
            if chosen in line.places:
                self.gather(offer, line.places[chosen], chosen, narrowed, seen)
            elif line.free.get(chosen) == "Nat" or any(chosen in subterms(need) for need in line.needs):
                offer.admit(*narrowed)
            elif line.free.get(chosen) in self.inputs:
                offer.finished.append(self.inputs[line.free[chosen]])

    def narrowed(self, name, needs, bounds):
        low, high = bounds
        for need in needs:
            strict = need[0] == "lt"
            if len(need) == 3 and need[0] in ("le", "lt") and need[2] == name and is_number(need[1]):
                low = max(low, int(need[1]) + strict)
            elif len(need) == 3 and need[0] in ("le", "lt") and need[1] == name and is_number(need[2]):
                high = min(high, int(need[2]) - strict)
            elif name in subterms(need):
                warn("not understood: " + write(need))
        return low, high

    def first_that_fits(self, number, name, tries=0):
        if tries > 4:
            return None
        offer = self.at(number, name)
        for found in (offer.values, offer.finished):
            if found:
                return found[0]
        if offer.bounds:
            return str(offer.bounds[0])
        for fit in offer.fits:
            filled = [self.filled_in(fit, word, tries) for word in arguments(fit.term)]
            if None not in filled:
                return (fit.term[0], *filled) if filled else fit.term
        return None

    def filled_in(self, fit, word, tries):
        if not is_open_name(word):
            return word
        if word in fit.places:
            return self.first_that_fits(fit.places[word], word, tries + 1)
        return self.inputs.get(fit.free.get(word))
