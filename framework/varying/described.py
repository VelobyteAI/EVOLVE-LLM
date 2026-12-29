"""described [PACKAGE...]   says what each part does that a search can offer, and what is decided at the places of a part, for these packages or for all

Both stand in the README.md of the part's package. The paragraph that begins with `PART` says what the part computes from what it is given.
The one that begins with `PART.PARAMETER` says what the part asks at this place, and what the rule there is given.
Each scheduler needs a description, and each part of a kind that the library has a chooser for. A place has one if its part says it.
Out: one JSON object with the descriptions, by PACKAGE.PART and by PACKAGE.PART.PARAMETER. An exit of 1 names those that are missing or too long.
"""
import json
import re
import sys

from .chooser import CHOOSERS
from .forms import part_of
from .library import Library, folder_of, packages

SCHEDULER = ("component.Component", ("component.Either", "serving.Handle", "packing.Channel"))
LONGEST = 420


def description(word):
    """What the README.md of its package says of a part or of a place in one"""
    package, _, name = word.partition(".")
    page = folder_of(package) and folder_of(package) / "README.md"
    if not page or not page.is_file():
        return None
    found = re.search(rf"^`{re.escape(name)}[ `][^\n]*(?:\n[^\n]+)*", page.read_text(), re.M)
    return found and " ".join(found.group().split())


def descriptions(terms):
    """What the parts of these terms do, by the names that the terms have here. A part that says nothing is left out"""
    found = {name: description(part_of(term)) for name, term in terms.items() if part_of(term)}
    return {name: said for name, said in found.items() if said}


def decided(term, path, library):
    """What the part around this place says of it"""
    around = term
    for step in path[:-1]:
        around = around[step]
    signature = path and part_of(around) and library.signature(part_of(around))
    return description(f"{part_of(around)}.{signature.names[path[-1] - 1]}") if signature else None


def offered(library):
    """The parts that a search can offer, by package"""
    parts = {package: [(f"{package}.{term if isinstance(term, str) else term[0]}", library.qualified(gives, package))
                       for _, _, term, gives in library.parts(package)] for package in packages()}
    kinds = {SCHEDULER, *(gives for package, made in parts.items() if package.startswith(CHOOSERS) for _, gives in made)}
    return {package: [part for part, gives in made if gives in kinds] for package, made in parts.items() if not package.startswith(CHOOSERS)}


def main():
    library = Library()
    parts = offered(library)
    asked = [part for package in sys.argv[1:] or parts for part in parts.get(package, ())]
    said = {part: description(part) for part in asked}
    places = {place: words for part in asked for name in library.signature(part).names for place in [f"{part}.{name}"] if (words := description(place))}
    print(json.dumps({word: words for word, words in (said | places).items() if words}, indent=1, ensure_ascii=False))
    wrong = [f"{part} has no description: library/engine/{part.partition('.')[0]}/README.md needs a paragraph that begins with `{part.partition('.')[2]}` and says what it does, which numbers matter, when it helps and what it costs"
             for part, words in said.items() if not words]
    wrong += [f"the description of {part} has {len(words)} characters, and {LONGEST} are the most" for part, words in (said | places).items() if words and len(words) > LONGEST]
    if wrong:
        raise SystemExit("\n".join(wrong))


if __name__ == "__main__":
    main()
