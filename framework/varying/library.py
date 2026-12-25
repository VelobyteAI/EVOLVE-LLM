from dataclasses import dataclass

from .evolve import ROOT
from .forms import arguments, is_number, part_of, read_forms, subterms


@dataclass
class Signature:
    names: list
    sorts: list
    premises: tuple
    gives: object


class Library:
    def __init__(self):
        self.packages, self.signatures = {}, {}

    def entries(self, package):
        if package not in self.packages:
            path = ROOT / "library/engine" / package / "package.evolve"
            self.packages[package] = read_forms(path.read_text())[0][2:] if path.is_file() else ()
        return self.packages[package]

    def rules(self):
        for path in sorted((ROOT / "library/engine").glob("*/package.evolve")):
            package = path.parent.name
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

    def signature(self, part):
        if part not in self.signatures:
            package, _, name = part.partition(".")
            self.signatures[part] = next(
                (Signature([word for word, *_ in taken], [self.qualified(sort, package) for _, sort in taken],
                           premises, self.qualified(gives, package))
                 for head, _, *rest in self.entries(package) if head == "impl"
                 for taken, premises, term, gives, *_ in [rest]
                 if (term if isinstance(term, str) else term[0]) == name), None)
        return self.signatures[part]

    def qualified(self, sort, package):
        if not isinstance(sort, str):
            return tuple(self.qualified(part, package) for part in sort)
        return f"{package}.{sort}" if sort[0].isupper() and sort not in ("Nat", "Prop") else sort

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
