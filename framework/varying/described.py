"""described [PACKAGE...]   says what each part does that a search can offer, and what is decided at the places of a part, for these packages or for all

Both stand in the README.md of the part's package, except for a chooser, which `chooser` describes. The paragraph that begins with `PART` says what the part computes from what it is given.
The one that begins with `PART.PARAMETER` says what the part asks at this place, and what the rule there is given.
Each scheduler needs a description, and each part of a kind that the library has a chooser for, also one without a program, since EVOLVE lists it too.
A place has one if its part says it. After the words of a part come the numbers that the library lists first for it, read from its package.
Out: one JSON object with the descriptions, by PACKAGE.PART and by PACKAGE.PART.PARAMETER, also of parts that need none and have one.
An exit of 1 names those that are missing or too long, that call the arguments of a part otherwise than its package, or that leave a number unexplained.
Parts whose pages still do that are listed in `unexplained`, beside this file. That list only gets shorter: a part that explains all its numbers has to leave it.
Whether a text is true, nothing here can tell.
"""
import json
import re
import sys
from pathlib import Path

from .chooser import CHOOSERS, chooses
from .evolve import ROOT
from .forms import part_of
from .library import Library, folder_of, packages

SCHEDULER = ("component.Component", ("component.Either", "serving.Handle", "packing.Channel"))
LONGEST = 420
OPEN = Path(__file__).with_name("unexplained")


def description(word):
    """What the README.md of its package says of a part or of a place in one"""
    package, _, name = word.partition(".")
    if package.startswith(CHOOSERS) and name == package:
        return chooses(package)
    page = folder_of(package) and folder_of(package) / "README.md"
    if not page or not page.is_file():
        return None
    found = re.search(rf"^`{re.escape(name)}[ `][^\n]*(?:\n[^\n]+)*", page.read_text(), re.M)
    return found and " ".join(found.group().split())


def unclear(part, library):
    """What an agent can't tell from the page of a part, though it sees the names that the package gives"""
    words, signature = description(part), library.signature(part)
    if not words or not signature:
        return []
    head, body = re.match(r"`([^`]*)`(.*)", words).groups()
    listed, told = head.split()[1:], " ".join(re.findall(r"`([^`]*)`", body))
    numbers = [name for name, sort in zip(signature.names, signature.sorts) if sort == "Nat"]
    silent = [name for name in numbers if not re.search(rf"(?<!\w){re.escape(name)}(?!\w)", told) and not description(f"{part}.{name}")]
    return ([f"the page of {part} calls its arguments {' '.join(listed)}, and its package {' '.join(signature.names)}"] if listed != [name for name in signature.names if name in listed] else []) + \
        [f"the page of {part} doesn't say what `{name}` decides: name it in the text, or give it a paragraph that begins with `{part.partition('.')[2]}.{name}`" for name in silent]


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


def started(part, library):
    """The description of a part, with the numbers that the library lists first for it"""
    words = description(part)
    first = library.usual_numbers(part) if words and library.signature(part) else {}
    return f"{words} Listed first: {', '.join(f'`{name}` {number}' for name, number in first.items())}." if first else words


def parts_of(library):
    """All parts by package, each with its sort"""
    return {package: [(f"{package}.{term if isinstance(term, str) else term[0]}", library.qualified(gives, package)) for _, _, term, gives in library.parts(package)]
            for package in packages()}


def offered(library):
    """The parts that need a description, by package"""
    parts = parts_of(library)
    kinds = {SCHEDULER, *(gives for package, made in parts.items() if package.startswith(CHOOSERS) for _, gives in made)}
    notions = {package: [(f"{package}.{name}", library.qualified(gives, package)) for name, gives in library.notions(package)] for package in parts}
    return {package: [part for part, gives in made + notions[package] if gives in kinds] for package, made in parts.items()}


def main():
    library = Library()
    needed, made = offered(library), parts_of(library)
    asked = {part: part in needed[package] for package in sys.argv[1:] or made if package in made for part in [*needed[package], *(part for part, _ in made[package])]}
    said = {part: words for part, needs in asked.items() if (words := description(part)) or needs}
    places = {place: words for part in asked if library.signature(part) for name in library.signature(part).names for place in [f"{part}.{name}"] if (words := description(place))}
    print(json.dumps({part: started(part, library) for part, words in said.items() if words} | places, indent=1, ensure_ascii=False))
    wrong = [f"{part} has no description: library/engine/{part.partition('.')[0]}/README.md needs a paragraph that begins with `{part.partition('.')[2]}` and says what it does, which numbers matter, when it helps and what it costs"
             for part, words in said.items() if not words]
    wrong += [f"the description of {part} has {len(words)} characters, and {LONGEST} are the most" for part, words in (said | places).items() if words and len(words) > LONGEST]
    known = OPEN.read_text().split()
    lacks = {part: unclear(part, library) for part in asked}
    wrong += [lack for part, found in lacks.items() if part not in known for lack in found]
    wrong += [f"{part} explains all its numbers now: take it off {OPEN.relative_to(ROOT)}, which only gets shorter" for part in known
              if not lacks.get(part) and (part in asked or not sys.argv[1:])]
    if wrong:
        raise SystemExit("\n".join(wrong) + "\nRead what a number decides off the code: whether a text is true, nothing here can tell")


if __name__ == "__main__":
    main()
