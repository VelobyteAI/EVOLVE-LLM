from .answers import Answer
from .forms import read_forms, subterms, swap, write
from .halves import BACK, Halves
from .selection import Selection


class Session:
    def __init__(self, evolve, library, log, problem, depth):
        self.evolve, self.library, self.log, self.problem, self.depth = evolve, library, log, problem, depth
        self.ports, self.begun = {}, None
        steps = self.read_steps(log)
        written = read_forms(evolve.helper("written_out", text="\n".join(map(write, steps))))
        self.read_ports(written)
        self.steps = self.written_steps(written) if written != steps else self.standing(steps)
        self.remember_ports(self.steps)
        self.back = None
        self.state_the_back()

    def selection(self):
        return Selection(self.steps, self.library)

    def read_steps(self, log):
        text = log.read_text()
        logs = read_forms(text[text.index("(log"):]) if "(log" in text else [()]
        steps = logs[0][1:]
        if not any(step[0] == "bind" for step in steps):
            raise SystemExit(f"{log} is no log")
        if any(step[0] == "rewrite" for step in steps):
            raise SystemExit(f"{log} exchanges parts after its choice: take those lines out first")
        return read_forms(self.evolve.helper("named", text="\n".join(map(write, steps))))

    def read_ports(self, steps):
        engine = next(step for step in steps if step[0] == "bind")
        for made in [step[1] for step in steps if step[0] == "name"]:
            said = self.evolve.helper("claims", self.problem, self.depth, made, write(engine[1:])).splitlines()
            if not said:
                raise SystemExit(f"EVOLVE does not say what is asked of {made}")
            fact, given, claim = said[0].split("|")
            port = self.evolve.keep(f"{made}.port", self.evolve.helper("one_port", given, claim))
            self.ports[made] = fact, port

    def stand(self, steps):
        return bool(self.evolve.standing(self.problem, [("log", *steps)]))

    def standing(self, steps):
        return steps if self.stand(steps) else self.refuse("does not accept the engine")

    def refuse(self, what):
        raise SystemExit(f"EVOLVE {what} of {self.log} for the problem {self.problem.name}: is that log built for another problem?")

    def written_steps(self, steps):
        if not self.ports and self.stand(steps):
            return steps
        made = [form for step in steps if step[0] == "name" for form in self.made_steps(step)]
        self.remember_ports(made)
        engine = next(step for step in steps if step[0] == "bind")
        found = self.a_log_for(self.problem, engine[1:], self.begun)
        return list(dict.fromkeys([*made, *found]))

    def a_log_for(self, problem, engine, begun=None):
        logs = self.evolve.logs_for(problem, self.depth, engine, begun)
        return logs[0][1:] if logs else self.refuse("finds no log for the engine, written out,")

    def made_steps(self, step):
        fact, port = self.ports[step[1]]
        found = self.a_log_for(port, ("port_back", swap(step[-1], "own", "ground")))
        return read_forms(self.evolve.helper("makes", step[1], fact, text="\n".join(map(write, found))))

    def remember_ports(self, steps):
        made = {step[1] for step in steps if step[0] == "name"}
        kept = [step for step in steps
                if step[0] == "name" or step[0] == "state" and any(name in subterms(step) for name in made)]
        self.begun = self.evolve.keep("begun", write(("log", *kept))) if made else None

    def state_the_back(self):
        bind = next(step for step in self.steps if step[0] == "bind")
        engine = bind[-1]
        halves = Halves(self.library, self.problem)
        at = halves.back_at(engine)
        for number, (claim, sort) in enumerate(halves.asked_of_back(engine)):
            problem = self.evolve.keep(f"back{number}.half", write(halves.problem_of_back(claim, sort)))
            if self.evolve.logs_for(problem, self.depth, (BACK, engine[at]), self.begun):
                self.back = problem, at
                stated = "state", swap(claim, BACK, engine[at])
                before = self.steps.index(bind)
                self.steps = [*self.steps[:before], *(() if stated in self.steps else (stated,)), *self.steps[before:]]
                return

    def problem_of(self, step):
        return self.ports[step[1]][1] if step[0] == "name" else self.problem

    def in_problem(self, step, term):
        return swap(term, "own", "ground") if step[0] == "name" else term

    def answers_for(self, selection):
        for at, holes in by_step(hole for hole in selection.holes if not hole.in_front).items():
            step = self.steps[at]
            opened = [selection.with_open(hole) for hole in holes]
            problem, engines = self.questions(step, [body[-1] for body in opened])
            log = self.begun if step[0] == "bind" else None
            for hole, answer in zip(holes, self.evolve.places(problem, self.depth, engines, log)):
                yield hole, Answer(answer[1:], self.inputs())

    def questions(self, step, terms):
        if step[0] == "name":
            return self.problem_of(step), [("port_back", self.in_problem(step, term)) for term in terms]
        if self.back:
            problem, at = self.back
            return problem, [(BACK, term[at]) for term in terms]
        return self.problem, [(step[1], term) for term in terms]

    def inputs(self):
        forms = read_forms(self.problem.read_text())[0][1:]
        return {sort: name for form in forms if form[0] == "inputs" for name, sort in form[1:]}


def by_step(holes):
    grouped = {}
    for hole in holes:
        grouped.setdefault(hole.step, []).append(hole)
    return grouped
