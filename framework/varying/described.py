"""described [PACKAGE...]   says what each part does that a search can offer, and what is decided at the places of a part, for these packages or for all

Both stand in the README.md of the part's package, except for a chooser, which `chooser` describes. The paragraph that begins with `PART` says what the part computes from what it is given.
The one that begins with `PART.PARAMETER` says what the part asks at this place, and what the rule there is given.
Each scheduler needs a description, and each part of a kind that the library has a chooser for, also one without a program, since EVOLVE lists it too.
A place has one if its part says it. After the words of a part come the numbers that the library lists first for it, read from its package.
Out: one JSON object with the descriptions, by PACKAGE.PART and by PACKAGE.PART.PARAMETER, also of parts that need none and have one, and under `undescribed` the parts that aren't fully described.
A part isn't if its text is missing or too long, calls the arguments otherwise than the package, or leaves a number unexplained. No search offers it by itself, and the reasons go to the standard error.
For packages named, an exit of 1 refuses that, so a branch answers for its own parts and for nobody else's. Parts listed in `unexplained`, beside this file, are let through. That list only gets shorter: a part that explains all its numbers has to leave it.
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


def places_of(part, library):
    """What the page of a part says of its arguments, by PACKAGE.PART.PARAMETER"""
    signature = library.signature(part)
    return {place: words for name in (signature.names if signature else ()) for place in [f"{part}.{name}"] if (words := description(place))}


def lacks(part, needs, library):
    """What is missing on the page of a part, in words for whoever writes it. A part that needs no description may do without a page"""
    package, _, name = part.partition(".")
    words = description(part)
    if not words:
        return [f"{part} has no description: library/engine/{package}/README.md needs a paragraph that begins with `{name}` and says what it does, which numbers matter, when it helps and what it costs"] if needs else []
    told = {part: words} | places_of(part, library)
    return [f"the description of {each} has {len(said)} characters, and {LONGEST} are the most" for each, said in told.items() if len(said) > LONGEST] + unclear(part, library)


def parts_in(names, library):
    """The parts of these packages, or of all, each with whether it needs a description"""
    needed, made = offered(library), parts_of(library)
    return {part: part in needed[package] for package in names or made if package in made for part in [*needed[package], *(part for part, _ in made[package])]}


def undescribed(library, names=()):
    """The parts that no search should offer by itself, since an agent couldn't tell what they or their numbers do, each with what is missing"""
    return {part: missing for part, needs in parts_in(names, library).items() if (missing := lacks(part, needs, library))}


def main():
    library, names = Library(), sys.argv[1:]
    parts, missing = parts_in(names, library), undescribed(library, names)
    said = {part: words for part in parts if (words := started(part, library))} | {place: words for part in parts for place, words in places_of(part, library).items()}
    print(json.dumps(said | dict(undescribed=list(missing)), indent=1, ensure_ascii=False))
    if missing and not names:
        print(f"{len(missing)} parts aren't fully described, so no search offers them by itself: {', '.join(missing)}", file=sys.stderr)
    known = OPEN.read_text().split()
    wrong = [lack for part, found in missing.items() if part not in known for lack in found]
    wrong += [f"{part} explains all its numbers now, or is gone: take it off {OPEN.relative_to(ROOT)}, which only gets shorter" for part in known
              if part not in missing and (not names or part.partition(".")[0] in names)]
    if wrong:
        print("\n".join(wrong) + "\nRead what a number decides off the code: whether a text is true, nothing here can tell", file=sys.stderr)
        sys.exit(bool(names))


if __name__ == "__main__":
    main()
