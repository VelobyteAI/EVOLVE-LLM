"""menu [--evolve EVOLVE] < ASKED   makes engines that hold several parts for a place and keep the ones that their numbers pick

In: one JSON object with `commit`, `problem`, `log` and `places`, which names for each site, such as "(yield 1000000001)", the parts to offer there, or null for all that fit.
Out: one JSON object with `commit`, `problem`, `left_out`, the parts that could not be finished and why, and `menus`. Each menu has a `log`, how many `engines` it holds, and
which parts at `places`. With the commit and the problem its log is ready for on_runners.py. Together the menus hold every combination. There are several if one would hold
more parts than the prover takes. That goes by the parts, not by the engines, so a few parts at many places give the most engines for one build.
An exit of 3 says why there is no such menu. EVOLVE is only asked here. What the log says is proved by the EVOLVE that builds it.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from itertools import product
from math import prod
from pathlib import Path

from .chooser import SHELF, Chooser, NoChooser, put
from .evolve import ROOT
from .forms import is_number, part_of, put_at, read_forms, short_name, subterms, swap, write
from .library import Library

PICK = "picking.Pick"
HOLE = "_"
LAST = "revoked"
DEEP = 4
MOST_PARTS = 50
MOST_MENUS = 32


class NoMenu(Exception):
    pass


def headed(form, head):
    return [part for part in form if not isinstance(part, str) and part[:1] == (head,)]


def field(form, head):
    return next((part[1:] for part in headed(form, head)), ())


class Session:
    evolve = ROOT / "evolve/evolve"

    def __init__(self, problem, log=""):
        self.process = subprocess.Popen([str(self.evolve), "session", "-p", str(problem)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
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
    """The members that fit at one place, with all that they leave open filled. What stands there today comes first"""

    def __init__(self, problem, site, place, wanted, work):
        self.place, self.left_out = place, {}
        asked = [(ask[1], member) for ask in place.asks for member in map(Member, headed(ask, "member")) if member.is_chooser]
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

    def shares(self, count):
        """The members in this many groups of about the same size"""
        names = list(self.terms)
        cuts = [at * len(names) // count for at in range(count + 1)]
        return [{name: self.terms[name] for name in names[low:high]} for low, high in zip(cuts, cuts[1:])]

    def joined(self, terms):
        """These members as one part that keeps the one that its numbers pick, the first by zeros, and what has to be stated of its branches"""
        steps = []

        def join(one, other):
            term = (self.chooser.term[0], "0", one, other)
            steps.append(("state", fact(self.atom, term)))
            return term

        return tree(list(terms.values()), join), steps


def parts_in(terms):
    return sum(isinstance(part, str) and bool(part_of(part)) for part in subterms(tuple(terms.values())))


def split(choices):
    """How the places share out their members, so that no menu holds more parts than the prover takes, in as few menus as possible"""
    counts = {site: 1 for site in choices}

    def size(site, count):
        return max(map(parts_in, choices[site].shares(count)))

    while sum(size(site, count) for site, count in counts.items()) > MOST_PARTS:
        open_ = [site for site, count in counts.items() if count < len(choices[site].terms)]
        if not open_ or prod(counts.values()) >= MOST_MENUS:
            offered = ", ".join(f"{len(choice.terms)} at (yield {site})" for site, choice in choices.items())
            raise NoMenu(f"every combination of these parts would take more than {MOST_MENUS} menus of {MOST_PARTS} parts: {offered}. Name the parts to offer, or fewer places")
        best = max(open_, key=lambda site: (size(site, counts[site]) - size(site, counts[site] + 1)) * counts[site])
        counts[best] += 1
    return [dict(zip(choices, shares)) for shares in product(*(choices[site].shares(count) for site, count in counts.items()))]


def git(*words, text=True, **options):
    return subprocess.run(["git", "-C", str(ROOT), *words], check=True, capture_output=True, text=text, **options).stdout


def names_in(commit):
    return set(git("ls-tree", "--name-only", f"{commit}:{SHELF}").split())


def packages_of(commit, shelf):
    """The packages that this commit has beside those of this checkout, laid out where EVOLVE finds them"""
    shelf.mkdir()
    if added := sorted(names_in(commit) - {path.name for path in (ROOT / SHELF).iterdir()}):
        subprocess.run(["tar", "-x", "-C", str(shelf)], input=git("archive", f"{commit}:{SHELF}", *added, text=False), check=True)


def committed(commit, files):
    """A commit on this one that adds these files to the library. No branch is moved"""
    with tempfile.TemporaryDirectory() as work:
        index = dict(os.environ, GIT_INDEX_FILE=f"{work}/index")
        git("read-tree", commit, env=index)
        for path, text in files.items():
            git("update-index", "--add", "--cacheinfo", f"100644,{git('hash-object', '-w', '--stdin', input=text).strip()},{SHELF}/{path}", env=index)
        return git("commit-tree", git("write-tree", env=index).strip(), "-p", commit, "-m", "Add the choosers that a menu needs").strip()


def kind_asked(place, library):
    """The sort of what stands here, by the first property it is asked for"""
    for ask in sorted(place.asks, key=lambda ask: len(write(ask[1]))):
        head, *given = ask[1] if not isinstance(ask[1], str) else ("",)
        if HOLE in given:
            package, _, name = head.partition(".")
            sort = next((entry[3] for entry in library.entries(package) if entry[0] == "mean" and entry[1] == name and entry[2] == ()), None)
            for _ in range(given.index(HOLE)):
                sort = sort and sort[2]
            if sort:
                return library.qualified(sort[1], package)
    raise NoMenu(f"no property of its own is asked of {write(place.term)}")


def missing_choosers(places, library):
    files = {}
    for place in places:
        if not any(member.is_chooser for member in place.members()):
            try:
                files |= Chooser(kind_asked(place, library), library).files()
            except NoChooser as why:
                raise NoMenu(f"no chooser can be made for {write(place.term)}: {why}")
    return files


def with_choices(steps, choices):
    """The log with each choice in its place, and with what is known of its parts stated before the first step that needs it"""
    steps = list(steps)
    engine = next(step for step in steps if step[0] == "bind")[2]
    for site, (whole, known) in choices.items():
        path = path_of(engine, site)
        changed = put_at(engine, path, whole)
        around = [(at_path(engine, path[:deep]), at_path(changed, path[:deep])) for deep in range(len(path))]
        found = [within(step, around) for step in steps]
        first = next(at for at, (old, new) in enumerate(zip(steps, found)) if old != new)
        steps, engine = [*found[:first], *known, *found[first:]], changed
    return "(log\n" + "".join(f"  {write(step)}\n" for step in steps) + ")"


def within(step, around):
    inside = set(subterms(step))
    return next((swap(step, old, new) for old, new in around if old in inside), step)


def menu(asked):
    problem, log, commit = ROOT / asked["problem"], asked["log"], asked["commit"]
    steps, entries = read_forms(log)[0][1:], read_forms(problem.read_text())[0][1:]
    wanted = {read_forms(site)[0][1]: members for site, members in asked["places"].items()}
    with tempfile.TemporaryDirectory() as work:
        shelf = Path(work, "library")
        packages_of(commit, shelf)
        os.environ["EVOLVE_LIBRARY"] = str(shelf)

        def seen():
            with Session(problem, log) as session:
                return {site: session.place(f"(yield {site})") for site in wanted}

        places = seen()
        if made := missing_choosers(places.values(), Library()):
            put(made, shelf)
            commit, places = committed(commit, made), seen()
        choices = {site: Choice(entries, site, places[site], members, work) for site, members in wanted.items()}
        menus = [dict(log=with_choices(steps, {site: choices[site].joined(terms) for site, terms in shares.items()}), engines=prod(map(len, shares.values())),
                      places={f"(yield {site})": list(terms) for site, terms in shares.items()}) for shares in split(choices)]
        with Session(problem) as session:
            for made in menus:
                stands = session.ask(f"(ask standing {made['log']})")
                if not headed(stands, "log"):
                    raise NoMenu(f"EVOLVE does not accept the menu with {made['places']}: {write(stands)[-500:]}")
    return dict(commit=commit, problem=asked["problem"], menus=menus, left_out={f"(yield {site})": choice.left_out for site, choice in choices.items() if choice.left_out})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--evolve", type=lambda word: Path(word).expanduser().resolve(), default=Session.evolve, help="the EVOLVE to ask, which has to answer `place`. This checkout's own if not given")
    Session.evolve = parser.parse_args().evolve
    os.environ.update(EVOLVE_HOST=str(ROOT), LC_ALL="C.UTF-8")
    try:
        print(json.dumps(menu(json.load(sys.stdin))))
    except NoMenu as why:
        print(why, file=sys.stderr)
        raise SystemExit(3)


if __name__ == "__main__":
    main()
