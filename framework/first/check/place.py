"""place.py LOG NAME low|high [first|feed]: the selection LOG with the package NAME in the place that its type names.
Says on standard error which place that is, or that it is a rule around the part that stands there."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ENGINES = "cut_guessing.cut_guessing", "running_ahead.running_ahead"
PIECES = "(scoring.Score feeding.Portion)"
# the type of a part, its place, and which argument of ranking or of each engine that is
PLACES = {
    "(scoring.Score scoring.Asked)": ("order", {"ranking.ranking": 2}),
    "(scoring.Score scoring.Stored)": ("worth", {"ranking.ranking": 3}),
    "drafting.Guesser": ("guesser", dict(zip(ENGINES, (5, 6)))),
    "drafting.Count": ("count", dict(zip(ENGINES, (6, 7)))),
    "gathering.Gathering": ("gather", {ENGINES[1]: 5}),
    "first": ("first", dict(zip(ENGINES, (3, 3)))),
    "feed": ("feed", dict(zip(ENGINES, (4, 4)))),
}
# rules around a part: what comes in goes inside them
AROUND = {"order": "begun_first.begun_first", "guesser": "second_chance.second_chance"}


class Term:
    def __init__(self, start, end, word, items):
        self.start, self.end, self.word, self.items = start, end, word, items

    @property
    def head(self):
        return self.items[0].word if self.items else None

    def __str__(self):
        return f"({' '.join(map(str, self.items))})" if self.word is None else self.word

    def lists(self):
        for item in self.items:
            if item.word is None:
                yield item
                yield from item.lists()


def read(text):
    stack, items = [], []
    for match in re.finditer(r"\(|\)|[^\s()]+", text):
        if match[0] == "(":
            stack.append((match.start(), items))
            items = []
        elif match[0] == ")":
            start, outer = stack.pop()
            outer.append(Term(start, match.end(), None, items))
            items = outer
        else:
            items.append(Term(match.start(), match.end(), match[0], []))
    return Term(0, len(text), None, items)


def part(name, pick):
    """The package's term with its smallest or largest known values, and its type. A part that it wraps stands as {}."""
    package = ROOT / f"library/engine/{name}/package.evolve"
    if not package.exists():
        raise SystemExit(f"there is no package {name}")
    facts = list(read(package.read_text()).lists())
    known = [str(fact) for fact in facts if fact.head == "know"]
    offered = [fact.items for fact in facts if fact.head == "impl" and str(fact.items[5]) in [*PLACES, PIECES]]
    if not offered:
        raise SystemExit(f"{name} offers nothing that has a place here")
    _, _, takes, needs, term, kind = offered[0][:6]
    if term.word:
        return f"{name}.{term}", str(kind)
    numbers = [str(taken.items[0]) for taken in takes.items if str(taken.items[1]) == "Nat"]
    wrapped = [str(taken.items[0]) for taken in takes.items if str(taken.items[1]) == str(kind)]
    if len(numbers) + len(wrapped) < len(takes.items):
        raise SystemExit(f"{name} takes more than numbers and a part of its own kind")
    # some packages know their values together, some each by itself
    together = re.compile(rf"\({term.head}((?: \d+){{{len(numbers)}}})[ )]")
    rows = [tuple(map(int, found.split())) for fact in known for found in together.findall(fact)] if numbers else []
    if rows:
        values = dict(zip(numbers, pick(rows)))
    else:
        fact_of = {str(need.items[1]): need.head for need in needs.items if len(need.items) == 2}
        values = {number: pick(int(v) for fact in known for v in re.findall(rf"\({fact_of[number]} (\d+)\)", fact)) for number in numbers}
    words = [str(values.get(str(item), "{}" if str(item) in wrapped else item)) for item in term.items[1:]]
    return f"({name}.{term.head} {' '.join(words)})", str(kind)


def placed(log, name, pick, pieces):
    term, kind = part(name, pick)
    if kind == PIECES:
        if not pieces:
            raise SystemExit(f"{name} is a rule for pieces: say first or feed")
        kind = pieces
    place, arguments = PLACES[kind]
    owner = next((found for found in read(log).lists() if found.head in arguments), None)
    if owner is None:
        raise SystemExit(f"this engine has no place for {place}")
    spot = owner.items[arguments[owner.head]]
    inner = spot.items[-1] if spot.head and spot.head == AROUND.get(place) else spot
    if "{}" in term:
        # a rule around a guesser stands where today's does; one around an order goes inside begun_first
        term, spot, place = term.replace("{}", str(inner)), spot if place == "guesser" else inner, f"rule around the {place}"
    else:
        spot = inner
    return place, log[:spot.start] + term + log[spot.end:]


def main(log, name, value, pieces=None):
    place, made = placed(Path(log).read_text(), name, {"low": min, "high": max}[value], pieces)
    print(place, file=sys.stderr)
    print(made, end="")


if __name__ == "__main__":
    main(*sys.argv[1:])
