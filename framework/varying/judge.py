from .forms import arguments, part_of, read_forms, swap, write


class Judge:
    def __init__(self, evolve, library):
        self.evolve, self.library = evolve, library
        said = evolve.helper("keeping_apart", evolve.keep("labels", ""))
        self.asked = [line.split("\t") for line in said.splitlines()]

    def lacking(self, problem, terms):
        wanted = {(sort, term): None for whole, sort in terms for term, sort in self.parts_in(whole, sort)}
        by_sort = {sort: term for sort, term in reversed(wanted)}
        open_places = [(sort, at) for sort in by_sort for at in range(len(self.asked))]
        labels = self.evolve.keep("labels", write(self.problem_with(problem, open_places)))
        taken = self.evolve.accepted(labels, [("bind", f"line_{number}", by_sort[sort])
                                             for number, (sort, _) in enumerate(open_places)])
        lines = {sort: [at for (other, at), yes in zip(open_places, taken) if yes and other == sort] for sort in by_sort}
        questions = [(term, at, atom) for sort, term in wanted for at in lines[sort] for atom in self.asked[at][1:]]
        shown = self.evolve.accepted(labels, [("state", swap(read_forms(atom)[0], "@", term)) for term, _, atom in questions])
        missing = {(term, at): [] for term, at, _ in questions}
        for (term, at, atom), yes in zip(questions, shown):
            if not yes:
                missing[term, at].append(read_forms(atom)[0][0])
        return {whole: self.lacks(whole, sort, lines, missing) for whole, sort in terms}

    def problem_with(self, problem, open_places):
        forms = {form[0]: form for form in read_forms(problem.read_text())[0][1:]}
        params = [(f"line_{number}", read_forms(self.asked[at][0])[0]) for number, (_, at) in enumerate(open_places)]
        kept = [forms[name] for name in ("inputs", "assume") if name in forms]
        return ("problem", kept[0], ("params", *params), *kept[1:], ("yield", "0", "Nat"), ("promise", "total"))

    def parts_in(self, term, sort):
        if not part_of(term):
            return
        yield term, sort
        signature = self.library.takes(term) if arguments(term) else None
        for part, inner in zip(arguments(term), signature.sorts if signature else ()):
            if inner != "Nat":
                yield from self.parts_in(part, inner)

    def lacks(self, term, sort, lines, missing):
        if lines[sort]:
            return min((missing[term, at] for at in lines[sort]), key=len)
        signature = self.library.takes(term) if arguments(term) else None
        inner = [self.lacks(part, other, lines, missing)
                 for part, other in zip(arguments(term), signature.sorts if signature else ())
                 if other != "Nat" and part_of(part)]
        return list(dict.fromkeys(name for names in inner for name in names))
