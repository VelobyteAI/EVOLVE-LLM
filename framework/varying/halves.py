from .forms import arguments, part_of, read_forms, subterms
from .selection import is_front

FRONT, BACK = "front", "back"


def words(term):
    return {word for word in subterms(term) if isinstance(word, str)}


class Halves:
    def __init__(self, library, problem):
        self.library = library
        self.forms = {form[0]: form[1:] for form in read_forms(problem.read_text())[0][1:]}
        self.inputs = {sort: name for name, sort in self.forms["inputs"]}

    def back_at(self, engine):
        return self.half_at(engine, False)

    def front_at(self, engine):
        return self.half_at(engine, True)

    def half_at(self, engine, front):
        signature = self.library.takes(engine)
        if not signature:
            return None
        package = part_of(engine).partition(".")[0]
        given = {f"{package}.{word}": today for word, today in zip(signature.names, arguments(engine))}
        halves = [at for at, sort in enumerate(signature.sorts, 1)
                  if "component.Component" in words(sort) and is_front(sort, given) == front]
        return halves[0] if len(halves) == 1 else None

    def asked_of_back(self, engine):
        at = self.back_at(engine)
        rules = list(self.library.rules()) if at else []
        found, seen, wanted = [], set(), [fact[0] for fact in self.forms["ensure"]]
        while rules and wanted:
            now = wanted.pop(0)
            if now in seen:
                continue
            seen.add(now)
            for taken, premises, facts in rules:
                for fact in (fact for fact in facts if fact[0] == now):
                    wanted.extend(premise[0] for premise in premises)
                    found.extend(self.claims(taken, premises, fact, engine, at))
        said = {term for fact in self.forms["ensure"] for term in subterms(fact)}
        return [(claim, sort) for claim, sort in dict.fromkeys(found) if all(isinstance(term, str) or term in said for term in claim[1:])]

    def claims(self, taken, premises, fact, engine, at):
        for joined in subterms(fact):
            if part_of(joined) != part_of(engine) or len(joined) != len(engine) or joined[at] not in taken:
                continue
            back = joined[at]
            names = {word: self.inputs.get(sort) for word, sort in taken.items()} | {back: BACK}
            for premise in premises:
                used = words(premise) & set(taken)
                if back in used and all(names[word] for word in used):
                    yield tuple(names.get(word, word) for word in premise), taken[back]

    def problem_of_back(self, claim, sort):
        inputs = [given for given in self.forms["inputs"] if given[0] in words(claim)]
        beyond = {name for name, _ in self.forms["inputs"]} - {name for name, _ in inputs}
        assumed = [fact for fact in self.forms["assume"] if not beyond & words(fact)]
        kept = tuple("result" if word == BACK else word for word in claim)
        return ("problem", ("inputs", *inputs), ("params", (BACK, sort)), ("assume", *assumed),
                ("require", claim), ("yield", BACK, sort), ("ensure", kept), ("promise", "total"))
