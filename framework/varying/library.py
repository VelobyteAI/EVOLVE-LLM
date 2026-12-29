import os
from dataclasses import dataclass
from pathlib import Path

from .evolve import ROOT
from .forms import arguments, is_number, part_of, read_forms, subterms


def shelves():
    """Where packages lie: here, and where EVOLVE_LIBRARY names more of them, as EVOLVE itself takes it"""
    return [ROOT / "library/engine", *(Path(more) for more in os.environ.get("EVOLVE_LIBRARY", "").split(":") if more)]


def folder_of(package):
    return next((shelf / package for shelf in shelves() if (shelf / package / "package.evolve").is_file()), None)


def packages():
    return sorted({path.parent.name for shelf in shelves() for path in shelf.glob("*/package.evolve")})


@dataclass
class Signature:
    names: list
    sorts: list
    premises: tuple
    gives: object


class Library:
    """The packages of these folders, or of all that lie here"""

    def __init__(self, folders=None):
        self.folders, self.packages, self.signatures = folders, {}, {}

    def names(self):
        return packages() if self.folders is None else sorted({path.parent.name for folder in self.folders for path in folder.glob("*/package.evolve")})

    def folder(self, package):
        if self.folders is None:
            return folder_of(package)
        return next((folder / package for folder in self.folders if (folder / package / "package.evolve").is_file()), None)

    def entries(self, package):
        if package not in self.packages:
            folder = self.folder(package)
            self.packages[package] = read_forms((folder / "package.evolve").read_text())[0][2:] if folder else ()
        return self.packages[package]

    def rules(self):
        for package in self.names():
            own = {entry[1] for entry in self.entries(package) if entry[0] == "mean"}
            for entry in self.entries(package):
                if entry[0] == "know":
                    taken, premises, facts = entry[2:5]
                    yield ({word: self.qualified(sort, package) for word, sort in taken},
                           *(self.in_full(terms, package, own) for terms in (premises, facts)))

    def in_full(self, term, package, own):
        if isinstance(term, str):
            return f"{package}.{term}" if term in own else term
        return tuple(self.in_full(part, package, own) for part in term)

    def parts(self, package):
        """What each part of a package takes, needs, is and gives"""
        return (entry[2:6] for entry in self.entries(package) if entry[0] == "impl")

    def notions(self, package):
        """The terms of a package that have no program, with the sort that each gives once it has all it takes"""
        programs = {term if isinstance(term, str) else term[0] for _, _, term, _ in self.parts(package)}
        for entry in self.entries(package):
            if entry[0] == "mean" and entry[1] not in programs:
                gives = entry[3]
                while gives[0] == "fn":
                    gives = gives[2]
                yield entry[1], gives

    def signature(self, part):
        if part not in self.signatures:
            package, _, name = part.partition(".")
            self.signatures[part] = next(
                (Signature([word for word, *_ in taken], [self.qualified(sort, package) for _, sort in taken],
                           premises, self.qualified(gives, package))
                 for taken, premises, term, gives in self.parts(package) if (term if isinstance(term, str) else term[0]) == name), None)
        return self.signatures[part]

    def qualified(self, sort, package):
        if not isinstance(sort, str):
            return tuple(self.qualified(part, package) for part in sort)
        return f"{package}.{sort}" if sort[0].isupper() and sort not in ("Nat", "Prop") else sort

    def without_openings(self, sort):
        """The first part of this sort that takes nothing and needs nothing"""
        return next((f"{package}.{term}" for package in self.names() for taken, premises, term, gives in self.parts(package)
                     if not taken and not premises and self.qualified(gives, package) == sort), None)

    def takes(self, term):
        signature = self.signature(part_of(term))
        return signature if signature and len(signature.names) == len(arguments(term)) else None

    def only_joins(self, part):
        signature = self.signature(part)
        return bool(signature) and len(signature.sorts) > 1 and all(sort == signature.gives for sort in signature.sorts)

    def first_listed(self, package, fits):
        facts = (entry[4] for entry in self.entries(package) if entry[0] == "know" and entry[2:4] == ((), ()))
        return next((term for fact in facts for term in subterms(fact) if fits(term)), None)

    def usual_numbers(self, part):
        package, _, name = part.partition(".")
        signature = self.signature(part)
        size = len(signature.names)

        def is_row(term):
            return len(term) == size + 1 and term[0] == name and all(map(is_number, term[1:]))

        row = self.first_listed(package, is_row) if size else None
        if row:
            return dict(zip(signature.names, row[1:]))
        usual = {}
        for word, sort in zip(signature.names, signature.sorts):
            condition = next((term[0] for term in subterms(signature.premises)
                              if not isinstance(term, str) and len(term) == 2 and term[1] == word), None)
            if sort == "Nat" and condition:
                owner, _, condition = condition.rpartition(".")
                listed = self.first_listed(owner or package,
                                           lambda term: len(term) == 2 and term[0] == condition and is_number(term[1]))
                if listed:
                    usual[word] = listed[1]
        return usual
