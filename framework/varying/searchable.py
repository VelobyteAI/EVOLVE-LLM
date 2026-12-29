"""searchable [--evolve EVOLVE] [--side front|back|all] [--beside N] LOG...   says of every place in an engine whether a search can vary it

Out: one JSON object for each place, one in a line: `holds`, what stands there, `asks`, what is asked of it, `decided`, what the place is for, and
for a part `listed`, how many others EVOLVE lists, `taken`, how many of them `put` takes once they are finished, `restated`, those that hold only if the log states anew what it
says of the old part, `refused`, the others with the property that isn't proved of the engine then, `open`, those that can't be finished, `menu`, the chooser for a menu or why there is none, and `described`, what each part does;
for a number `range`, `tried`, values in it with whether `put` takes them, and `restated` as above. `fixed` says why there is nothing to vary.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import tempfile

from .built_for import engine_of
from .chooser import Chooser, NoChooser
from .described import decided, descriptions
from .evolve import ROOT, Evolve
from .forms import is_number, part_of, put_at, read_forms, short_name, subterms, swap, write
from .library import Library
from .menu import Alone, NoMenu, Session, at_path, field, headed, path_of, sort_at, within
from .opened import NoRange, Ranges
from .selection import Selection

JOINED = "joint.together"


def reason(why):
    lost = [part for part in subterms(why) if not isinstance(part, str) and part and part[0] in ("unproved", "refuted", "unfinished", "value-of-another-sort")]
    if not lost:
        return write(why)[:120]
    atom = lost[0][1] if len(lost[0]) > 1 else ""
    return f"{lost[0][0]} {atom if isinstance(atom, str) else atom[0]}"


class Engine:
    def __init__(self, path, given, work):
        self.name, found = path.name.removesuffix("-log"), engine_of(path, given)
        self.problem = found.problem
        steps = read_forms(found.text)[0][1:]
        self.steps = read_forms(Evolve(work, 300).helper("written_out", text="\n".join(map(write, steps))))
        self.text = write(("log", *self.steps))
        self.term = next(step for step in self.steps if step[0] == "bind")[2]
        self.names = {hole.path[1:]: hole.name for hole in Selection([("bind", "engine", self.term)], Library()).holes}

    def side(self, path):
        return "back" if self.term[0] == JOINED and path[:1] == (len(self.term) - 1,) else "front"


class Asking:
    """One engine that EVOLVE keeps open, and the exchanges that are tried in it"""

    def __init__(self, engine, work):
        self.engine, self.library, self.work = engine, Library(), work
        self.ranges = Ranges(self.library)
        self.entries = read_forms(engine.problem.read_text())[0][1:]
        self.session = Session(engine.problem, engine.text)

    def tried(self, site, term):
        self.session.ask("(mark before)")
        try:
            self.session.ask(f"(put {site} {write(term)})")
            return None
        except NoMenu as why:
            return reason(why.said)
        finally:
            self.session.ask("(back before)")

    def lacks(self, path, term):
        """Why the engine doesn't stand with this part, though everything that the log states is stated of it too. None if it does stand"""
        old, new = self.engine.term, put_at(self.engine.term, path, term)
        around = [(at_path(old, path[:deep]), at_path(new, path[:deep])) for deep in range(len(path) + 1)]
        lost = None
        with Session(self.engine.problem) as session:
            for step in self.engine.steps:
                changed = within(step, around)
                for each in (changed,) if step[0] != "state" or changed == step else (step, changed):
                    try:
                        session.ask(f"(do {write(each)})")
                    except NoMenu as why:
                        if step[0] == "bind":
                            return lost or reason(why.said)
                        lost = lost or reason(why.said)
        return None

    def of(self, site, path):
        place, term = self.session.place(site), at_path(self.engine.term, path)
        told = dict(engine=self.engine.name, side=self.engine.side(path), site=site, place=self.engine.names.get(path, ""), holds=write(term)[:80], asks=[write(ask[1])[:120] for ask in place.asks], decided=decided(self.engine.term, path, self.library))
        if is_number(term):
            return told | self.number(site, path, term, place)
        if not part_of(term):
            own = any(step[:2] == ("name", term) for step in self.engine.steps)
            return told | dict(fixed="a name that the log gives, and no place in the engine lies in it" if own else "an input of the problem")
        if not place.asks:
            return told | dict(fixed="EVOLVE names nothing that is asked of it")
        return told | self.part(site, path, place)

    def number(self, site, path, term, place):
        around, name = at_path(self.engine.term, path[:-1]), self.engine.names.get(path, "")
        listed = sorted({int(member.term) for member in place.members() if is_number(member.term)})
        try:
            range_, _ = self.ranges.of(name, part_of(around), self.library.signature(part_of(around)).names[path[-1] - 1])
        except NoRange as why:
            return dict(listed=listed, fixed=str(why))
        low, high = range_.least, range_.most
        inner = next((value for value in range(low, high + 1) if value not in (*listed, int(term), low)), high)
        tried = {str(value): self.tried(site, str(value)) or "taken" for value in dict.fromkeys((low, inner, high))}
        return dict(range=[low, high], tried=tried, restated=[value for value, said in tried.items() if said != "taken" and self.lacks(path, value) is None])

    def part(self, site, path, place):
        members = {(write(member.term), write(field(member.form, "by"))): member for member in place.members() if not member.is_chooser and "chosen" not in member.form and not is_number(member.term)}
        if not members:
            return dict(listed=0, taken=0, fixed="nothing else in the library fits")
        found = dict(listed=len(members), taken=0, restated=[], refused={}, open={}, menu=self.menu(path, place), described=descriptions({short_name(term): term for term in (place.term, *(member.term for member in members.values()))}))
        for name, term in self.finished(path, place, members.values()):
            if isinstance(term, NoMenu):
                found["open"][name] = str(term)[:160]
            elif self.tried(site, term) is None:
                found["taken"] += 1
            elif why := self.lacks(path, term):
                found["refused"][name] = why
            else:
                found["restated"].append(name)
        return found

    def finished(self, path, place, members):
        atom = min((ask[1] for ask in place.asks), key=lambda each: len(write(each)))
        try:
            sort = sort_at(self.engine.term, path, self.library)
        except NoMenu as why:
            yield from ((short_name(member.term), member.term if not member.opens else why) for member in members)
            return
        with Alone(self.entries, self.engine.steps, atom, sort, place.term, Path(self.work, f"alone-{id(self)}")) as alone:
            for member in members:
                try:
                    yield short_name(member.term), alone.finished(member)
                except NoMenu as why:
                    yield short_name(member.term), self.filled(member, sort, place.term) or why

    def filled(self, member, sort, today):
        """The member with inputs of the problem, and today's part where it takes one of its own kind. None if it leaves anything else open"""
        inputs = {write(kind): name for name, kind in field(self.entries, "inputs")} | {write(sort): today}
        term = member.term
        for name, kind in member.opens:
            if write(kind) not in inputs:
                return None
            term = swap(term, name, inputs[write(kind)])
        return term

    def menu(self, path, place):
        found = [short_name(member.term) for member in place.members() if member.is_chooser]
        if found:
            return found[0]
        try:
            return Chooser(sort_at(self.engine.term, path, self.library), self.library).name + ", to be made"
        except (NoChooser, NoMenu) as why:
            return f"none: {why}"


def sites(engine):
    with Session(engine.problem, engine.text) as session:
        for _, site, _ in headed(session.ask("(ask sites)"), "site"):
            if site == ("yield",):
                yield write(site), ()
                continue
            try:
                yield write(site), tuple(path_of(engine.term, site[1]))
            except NoMenu:
                pass


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--evolve", type=lambda word: Path(word).expanduser().resolve(), default=Session.evolve, help="the EVOLVE to ask, which has to answer `place`")
    parser.add_argument("--side", choices=("front", "back", "all"), default="all")
    parser.add_argument("--beside", type=int, default=2, help="how many places are asked about at once")
    parser.add_argument("logs", nargs="+", type=lambda word: Path(word).resolve())
    options = parser.parse_args()
    Session.evolve = options.evolve
    os.environ.update(EVOLVE_HOST=str(ROOT), LC_ALL="C.UTF-8")
    with tempfile.TemporaryDirectory() as work:
        for log in options.logs:
            engine = Engine(log, None, Path(work))
            asked = [(site, path) for site, path in sites(engine) if options.side in ("all", engine.side(path))]

            def share(places):
                asking = Asking(engine, work)
                with asking.session:
                    for site, path in places:
                        print(json.dumps(asking.of(site, path)), flush=True)

            with ThreadPoolExecutor(options.beside) as pool:
                list(pool.map(share, (asked[at::options.beside] for at in range(options.beside))))


if __name__ == "__main__":
    main()
