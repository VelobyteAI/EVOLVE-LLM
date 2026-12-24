import subprocess

from .choices import Choices, Number
from .evolve import warn
from .forms import short_name
from .judge import NOT_KNOWN, Judge
from .selection import Selection
from .session import by_step


class Domains:
    def __init__(self, session, library, evolve):
        self.session, self.library, self.evolve = session, library, evolve
        self.selection = Selection(session.steps, library)
        self.choices, self.numbers = {}, {}
        for hole, answer in session.answers_for(self.selection):
            self.read_answer(hole, answer)
        self.drop_what_does_not_stand()
        self.unshown = self.judge()

    def read_answer(self, hole, answer):
        if hole.is_number:
            offer, _ = answer.about("here")
            offer.values.sort(key=int)
            if offer.values or offer.bounds:
                self.numbers[hole.name] = Number(hole.name, 0, offer, hole.today)
        else:
            self.choices[hole.name] = Choices(hole, answer, self.selection, self.library).all()

    def drop_what_does_not_stand(self):
        logs = {(place, choice.name): self.selection.log_with(place, choice)
                for place, choices in self.choices.items() for choice in choices}
        standing = self.evolve.standing(self.session.problem, logs.values()) if logs else set()
        for place, choices in self.choices.items():
            for choice in [choice for choice in choices if logs[place, choice.name] not in standing]:
                warn(f"{choice.name} at {place} does not stand with its first numbers")
                choices.remove(choice)
        self.choices = {place: choices for place, choices in self.choices.items() if choices}

    def judge(self):
        try:
            judge = Judge(self.evolve, self.library)
            if not judge.asked:
                raise SystemExit("EVOLVE does not say what keeps clients apart")
            return {place: found for at, holes in by_step(self.selection.holes).items()
                    for place, found in self.judge_step(judge, self.session.steps[at], holes).items()}
        except (SystemExit, subprocess.TimeoutExpired) as stopped:
            warn(f"not known what keeps clients apart: {stopped}")
            return {place: {name: NOT_KNOWN for name in self.names_at(place)} for place in self.choices}

    def names_at(self, place):
        return [short_name(self.selection.by_name[place].today), *(choice.name for choice in self.choices[place])]

    def judge_step(self, judge, step, holes):
        terms = {hole.name: [self.session.in_problem(step, term) for term in
                             (hole.today, *(choice.term for choice in self.choices[hole.name]))]
                 for hole in holes if hole.name in self.choices}
        sorted_terms = [(term, self.selection.by_name[place].sort) for place, found in terms.items() for term in found]
        lacking = judge.lacking(self.session.problem_of(step), sorted_terms) if sorted_terms else {}
        return {place: {name: lacking[term] for name, term in zip(self.names_at(place), found) if lacking[term]}
                for place, found in terms.items()}
