from .judge import NOT_KNOWN

ONE_IS_ENOUGH = ("goes_first", "goes_out")
WANTED = ("begun_before_new",)


class Direction:
    def __init__(self, evolve, library):
        self.evolve, self.library = evolve, library

    def lacking(self, problem, terms):
        questions = [(term, name) for term, sort in dict(terms).items() for name in self.statements(sort)]
        if not questions:
            return {term: [] for term, _ in terms}
        said = self.evolve.verdicts(problem, [("state", (name, term)) for term, name in questions], "unproved", "refuted")
        shown = dict(zip(questions, said))
        return {term: self.lacks([(name, shown[term, name]) for name in self.statements(sort)]) for term, sort in terms}

    def statements(self, sort):
        return [f"{package}.{entry[1]}" for package in (*ONE_IS_ENOUGH, *WANTED) for entry in self.library.entries(package)
                if entry[0] == "mean" and self.library.qualified(entry[3], package) == ("fn", sort, "Prop")]

    def lacks(self, answers):
        if any(shown is None for _, shown in answers):
            return NOT_KNOWN
        missing = [name for name, shown in answers if not shown]
        if len(missing) == len(answers):
            return missing
        return [name for name in missing if name.partition(".")[0] in WANTED]
