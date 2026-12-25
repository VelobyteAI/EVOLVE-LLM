from .forms import arguments, part_of, read_forms, swap, write

NOT_KNOWN = ["not known"]
OWN_TEXT, OWN_WORDS = "own_guesses.Own_text", "own_words.Own_words"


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
        binds = [("bind", f"line_{number}", by_sort[sort]) for number, (sort, _) in enumerate(open_places)]
        taken = self.evolve.verdicts(labels, binds, "value-of-another-sort")
        for (sort, at), yes in zip(open_places, taken):
            if yes is None or sort == self.asks_about(at) and not yes:
                raise SystemExit(f"EVOLVE does not say whether {write(by_sort[sort])} is what {write(self.asks_about(at))} means")
        lines = {sort: [at for (other, at), yes in zip(open_places, taken) if yes and other == sort] for sort in by_sort}
        questions = [(term, at, atom) for sort, term in wanted for at in lines[sort] for atom in self.asked[at][1:]]
        states = [("state", swap(read_forms(atom)[0], "@", term)) for term, _, atom in questions]
        shown = self.evolve.verdicts(labels, states, "unproved", "refuted")
        missing = {(term, at): [] for term, at, _ in questions}
        for (term, at, atom), yes in zip(questions, shown):
            if yes is None:
                missing[term, at] = NOT_KNOWN
            elif not yes and missing[term, at] is not NOT_KNOWN:
                missing[term, at].append(read_forms(atom)[0][0])
        self.ask_for_own_words(labels, missing)
        return {whole: self.lacks(whole, sort, lines, missing) for whole, sort in terms}

    def ask_for_own_words(self, labels, missing):
        lacking = [at for at, names in missing.items() if OWN_TEXT in names]
        terms = list(dict.fromkeys(term for term, _ in lacking))
        said = self.evolve.verdicts(labels, [("state", (OWN_WORDS, term)) for term in terms], "unproved", "refuted")
        shown = dict(zip(terms, said))
        for term, at in lacking:
            if shown[term] is None:
                missing[term, at] = NOT_KNOWN
            elif not shown[term]:
                missing[term, at].append(OWN_WORDS)

    def asks_about(self, at):
        return read_forms(self.asked[at][0])[0]

    def problem_with(self, problem, open_places):
        forms = {form[0]: form for form in read_forms(problem.read_text())[0][1:]}
        params = [(f"line_{number}", self.asks_about(at)) for number, (_, at) in enumerate(open_places)]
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
        if lines.get(sort):
            return min((missing[term, at] for at in lines[sort]), key=len)
        return NOT_KNOWN if self.hides_a_judged_part(term, lines) else []

    def hides_a_judged_part(self, term, lines):
        if not part_of(term) or not arguments(term):
            return False
        signature = self.library.takes(term)
        if not signature:
            return True
        return any(sort != "Nat" and (lines.get(sort) or self.hides_a_judged_part(part, lines))
                   for part, sort in zip(arguments(term), signature.sorts))
