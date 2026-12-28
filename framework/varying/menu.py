import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from math import prod
from pathlib import Path

from .evolve import ROOT
from .forms import is_number, put_at, read_forms, short_name, subterms, swap, write

PICK = "picking.Pick"
HOLE = "_"
LAST = "revoked"
DEEP = 4


class NoMenu(Exception):
    pass


def headed(form, head):
    return [part for part in form if not isinstance(part, str) and part[:1] == (head,)]


def field(form, head):
    return next((part[1:] for part in headed(form, head)), ())


class Session:
    def __init__(self, problem, log=""):
        self.process = subprocess.Popen([str(ROOT / "evolve/evolve"), "session", "-p", str(problem)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.send(log)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.process.stdin.close()
        self.process.wait()
        self.process.stdout.close()

    def send(self, form):
        self.process.stdin.write(form + "\n")
        self.process.stdin.flush()

    def ask(self, form):
        """The last that EVOLVE says to this form. A put can be several steps, and each says something"""
        self.send(form)
        self.send(f"(ask {LAST})")
        heard = []
        while f"({LAST}" not in "".join(heard[-1:]):
            line = self.process.stdout.readline()
            if not line:
                raise SystemExit(f"EVOLVE ended at {form[:200]}")
            heard.append(line)
        said = read_forms("".join(heard))[:-1]
        if wrong := next((each for each in said if each[0] in ("refused", "error", "not-put")), None):
            raise NoMenu(f"EVOLVE refuses {form[:200]}: {write(wrong)[-300:]}")
        return said[-1]

    def place(self, site):
        return Place(self.ask(f"(ask place {site})"))

    def still_open(self):
        names = dict(field(self.ask("(ask state)"), "params"))
        return [(write(site), names[term]) for _, site, term in headed(self.ask("(ask sites)"), "site") if isinstance(term, str) and term in names]


@dataclass
class Member:
    form: tuple

    @property
    def term(self):
        return self.form[1]

    @property
    def opens(self):
        return next(iter(field(self.form, "opens")), ())

    @property
    def parts(self):
        return [sort for _, sort in self.opens if sort != "Nat"]

    @property
    def is_chooser(self):
        return any(need[0] == PICK for need in field(self.form, "needs"))


class Place:
    def __init__(self, said):
        self.term, self.asks = said[2], headed(said, "asks")

    def members(self):
        found = [Member(form) for ask in self.asks for form in headed(ask, "member")]
        return [member for member in found if field(member.form, "fits") != ("no",)]

    def number(self):
        listed = [member.term for member in self.members() if is_number(member.term)]
        free = [field(each, "needs") for ask in self.asks for each in headed(ask, "any") if each[1] == "Nat"]
        return listed[0] if listed else str(max(map(least, free), default=0))


def least(needs):
    return max((int(low) + (relation == "lt") for relation, low, high in needs if high == HOLE and is_number(low)), default=0)


def fact(atom, term):
    if isinstance(atom, str):
        return term if atom == HOLE else atom
    return tuple(fact(part, term) for part in atom)


def path_of(term, site):
    """Where a site of EVOLVE is in a written term. EVOLVE takes one argument at a time, so 1 is the last of them and 0 all before it"""
    path, cut = [], 0
    for step in site:
        if step == "0":
            cut += 1
        else:
            path.append(len(term) - 1 - cut)
            term, cut = term[path[-1]], 0
    if cut:
        raise NoMenu(f"(yield {site}) is a part without all of its arguments")
    return path


def at_path(term, path):
    for step in path:
        term = term[step]
    return term


def tree(terms, join):
    if len(terms) == 1:
        return terms[0]
    half = (len(terms) + 1) // 2
    return join(tree(terms[:half], join), tree(terms[half:], join))


class Choice:
    """The members that fit at one place, joined into one part that keeps the member a number picks. What stands there today is picked by zeros"""

    def __init__(self, problem, site, place, wanted, work):
        self.place, self.steps, self.left_out = place, [], {}
        asked = [(ask[1], member) for ask in place.asks for member in map(Member, headed(ask, "member")) if member.is_chooser]
        if not asked:
            raise NoMenu(f"no chooser of the library fits at (yield {site}), which is asked for {', '.join(write(ask[1]) for ask in place.asks) or 'nothing'}")
        self.atom, self.chooser = min(asked, key=lambda each: len(write(each[0])))
        offered = {short_name(member.term): member for member in place.members() if not member.is_chooser}
        if unknown := sorted(set(wanted or ()) - offered.keys()):
            raise NoMenu(f"{', '.join(unknown)} does not fit at (yield {site}). These do: {', '.join(sorted(offered))}")
        self.terms = {short_name(place.term): place.term}
        sort = self.chooser.parts[0]
        alone = Path(work, site)
        alone.write_text(write(("problem", *[entry for entry in problem if entry[0] in ("inputs", "assume")], ("params", ("part", sort)),
                                ("require", fact(self.atom, "part")), ("yield", "part", sort), ("ensure", fact(self.atom, "result")), ("promise", "total"))))
        with Session(alone) as session:
            for name in wanted or offered:
                if name not in self.terms:
                    try:
                        self.terms[name] = self.finished(session, offered[name])
                    except NoMenu as why:
                        self.left_out[name] = str(why)
        self.whole = tree(list(self.terms.values()), self.join)

    def finished(self, session, member):
        """The member with all that it leaves open. A number takes the first value that the library lists, and a part of the same kind takes today's"""
        session.ask("(mark before)")
        try:
            session.ask(f"(put (yield) {write(member.form)})")
            for _ in range(DEEP):
                left = session.still_open()
                if not left:
                    return session.place("(yield)").term
                for site, sort in left:
                    session.ask(f"(put {site} {self.within(session.place(site), sort)})")
            raise NoMenu(f"it opens parts more than {DEEP} deep")
        finally:
            session.ask("(back before)")

    def within(self, place, sort):
        if sort == "Nat":
            return place.number()
        if any(ask[1] == self.atom for ask in place.asks):
            return write(self.place.term)
        fitting = [member for member in place.members() if not member.is_chooser]
        if not fitting:
            raise NoMenu(f"nothing fits the {write(sort)} in it")
        return write(min(fitting, key=lambda member: (len(member.parts), len(member.opens))).form)

    def join(self, one, other):
        term = (self.chooser.term[0], "0", one, other)
        self.steps.append(("state", fact(self.atom, term)))
        return term


def with_choices(steps, choices):
    """The log with each choice in its place, and with what is known of its parts stated before the first step that needs it"""
    steps = list(steps)
    engine = next(step for step in steps if step[0] == "bind")[2]
    for site, choice in choices.items():
        path = path_of(engine, site)
        changed = put_at(engine, path, choice.whole)
        around = [(at_path(engine, path[:deep]), at_path(changed, path[:deep])) for deep in range(len(path))]
        found = [within(step, around) for step in steps]
        first = next(at for at, (old, new) in enumerate(zip(steps, found)) if old != new)
        steps, engine = [*found[:first], *choice.steps, *found[first:]], changed
    return "(log\n" + "".join(f"  {write(step)}\n" for step in steps) + ")"


def within(step, around):
    inside = set(subterms(step))
    return next((swap(step, old, new) for old, new in around if old in inside), step)


def menu(asked):
    problem, log = ROOT / asked["problem"], asked["log"]
    steps = read_forms(log)[0][1:]
    with tempfile.TemporaryDirectory() as work, Session(problem, log) as session:
        sites = [read_forms(site)[0][1] for site in asked["places"]]
        entries = read_forms(problem.read_text())[0][1:]
        choices = {site: Choice(entries, site, session.place(f"(yield {site})"), wanted, work) for site, wanted in zip(sites, asked["places"].values())}
        made = with_choices(steps, choices)
        with Session(problem) as other:
            stands = other.ask(f"(ask standing {made})")
        if not headed(stands, "log"):
            raise NoMenu(f"EVOLVE does not accept the menu: {write(stands)[-500:]}")
    return dict(commit=asked["commit"], problem=asked["problem"], log=made, engines=prod(len(choice.terms) for choice in choices.values()),
                places={f"(yield {site})": dict(members=list(choice.terms), left_out=choice.left_out) for site, choice in choices.items()})


def main():
    os.environ.update(EVOLVE_HOST=str(ROOT), LC_ALL="C.UTF-8")
    try:
        print(json.dumps(menu(json.load(sys.stdin))))
    except NoMenu as why:
        print(why, file=sys.stderr)
        raise SystemExit(3)


if __name__ == "__main__":
    main()
