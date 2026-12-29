"""described [PACKAGE...]   says what each part does that a search can offer, for these packages or for all

A part says it itself: the description is the paragraph of its package's README.md that begins with the part's name in backquotes.
Each scheduler needs one, and each part of a kind that the library has a chooser for.
Out: one JSON object with the description of each such part. An exit of 1 names those that have none or too long a one.
"""
import json
import re
import sys

from .chooser import CHOOSERS
from .forms import part_of
from .library import Library, folder_of, packages

SCHEDULER = ("component.Component", ("component.Either", "serving.Handle", "packing.Channel"))
LONGEST = 420


def description(part):
    package, _, name = part.partition(".")
    page = folder_of(package) and folder_of(package) / "README.md"
    if not page or not page.is_file():
        return None
    found = re.search(rf"^`{re.escape(name)}\b[^\n]*(?:\n[^\n]+)*", page.read_text(), re.M)
    return found and " ".join(found.group().split())


def descriptions(terms):
    """What the parts of these terms do, by the names that the terms have here. A part that says nothing is left out"""
    found = {name: description(part_of(term)) for name, term in terms.items() if part_of(term)}
    return {name: said for name, said in found.items() if said}


def offered(library):
    """The parts that a search can offer, by package"""
    parts = {package: [(f"{package}.{term if isinstance(term, str) else term[0]}", library.qualified(gives, package))
                       for _, _, term, gives in library.parts(package)] for package in packages()}
    kinds = {SCHEDULER, *(gives for package, made in parts.items() if package.startswith(CHOOSERS) for _, gives in made)}
    return {package: [part for part, gives in made if gives in kinds] for package, made in parts.items() if not package.startswith(CHOOSERS)}


def main():
    parts = offered(Library())
    said = {part: description(part) for package in sys.argv[1:] or parts for part in parts.get(package, ())}
    print(json.dumps({part: words for part, words in said.items() if words}, indent=1, ensure_ascii=False))
    wrong = [f"{part} has no description: library/engine/{part.partition('.')[0]}/README.md needs a paragraph that begins with `{part.partition('.')[2]}` and says what it does, which numbers matter, when it helps and what it costs"
             for part, words in said.items() if not words]
    wrong += [f"the description of {part} has {len(words)} characters, and {LONGEST} are the most" for part, words in said.items() if words and len(words) > LONGEST]
    if wrong:
        raise SystemExit("\n".join(wrong))


if __name__ == "__main__":
    main()
