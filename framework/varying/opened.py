import json
import os
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .evolve import ROOT, Evolve
from .forms import is_number, part_of, put_at, read_forms, subterms, write
from .handed import LARGEST_NUMBER
from .library import Library
from .selection import Selection
from .session import Session

FIRST = ROOT / "framework/first"
PROBLEM = FIRST / "conversing"
LIMITS = int(re.search(r"^limits_size = (\d+)$", (FIRST / "worker/specs/Start.antt").read_text(), re.M)[1])

SORTS = """from Rattle.component.specs use Component, Either
from Rattle.contract.specs use Ground
from Rattle.conversing.types use Menu
from Rattle.ordinary.types use plain-Book as Book
from Rattle.serving.specs use Client, Dialect, Handle
"""


class CannotOpen(SystemExit):
    pass


@dataclass
class Range:
    least: int
    most: int

    @property
    def size(self):
        return self.most - self.least


@dataclass
class Number:
    name: str
    word: str
    today: str
    path: tuple
    range: Range
    asked: bool


class Ranges:
    def __init__(self, library):
        self.library, self.found = library, {}
        for path in sorted((ROOT / "library/engine").glob("*/package.evolve")):
            for entry in library.entries(path.parent.name):
                if entry[0] == "know" and len(entry[2]) == 1 and entry[2][0][1] == "Nat":
                    self.read(path.parent.name, entry[2][0][0], entry[3], entry[4])

    def read(self, package, number, premises, facts):
        found = self.between(number, premises)
        for fact in facts if found else ():
            if len(fact) == 2 and fact[1] == number:
                condition = self.whole(fact[0], package)
                if condition not in self.found or self.found[condition].size < found.size:
                    self.found[condition] = found

    def between(self, number, premises):
        least, most = 0, None
        for premise in premises:
            if len(premise) != 3 or premise[0] not in ("le", "lt"):
                return None
            _, low, high = premise
            strict = premise[0] == "lt"
            if high == number and is_number(low):
                least = max(least, int(low) + strict)
            elif low == number and is_number(high):
                most = min(int(high) - strict, LARGEST_NUMBER if most is None else most)
            else:
                return None
        return None if most is None else Range(least, most)

    def whole(self, condition, package):
        return condition if "." in condition else f"{package}.{condition}"

    def of(self, name, part, number):
        premises = [premise for premise in self.library.signature(part).premises if number in subterms(premise)]
        if not premises:
            return Range(0, LARGEST_NUMBER), False
        if len(premises) > 1 or len(premises[0]) != 2:
            raise CannotOpen(f"{name} is bound to more than a range of its own: {' '.join(map(write, premises))}")
        condition = self.whole(premises[0][0], part.partition(".")[0])
        if condition not in self.found:
            raise CannotOpen(f"{name} has no range: no line in the library says for which numbers ({condition} {number}) holds")
        return self.found[condition], True


class Opened:
    def __init__(self, steps, library):
        if any(step[0] in ("name", "rewrite") for step in steps) or [step[0] for step in steps].count("bind") != 1:
            raise CannotOpen("only a log that writes one engine out in a single step can be opened")
        self.steps = [step for step in steps if step[0] != "bind" and not any(map(is_number, subterms(step)))]
        self.engine = next(step for step in steps if step[0] == "bind")[2]
        ranges, selection = Ranges(library), Selection([("bind", "engine", self.engine)], library)
        self.numbers = [self.number(hole, ranges) for hole in selection.holes if hole.is_number]
        words = [number.word for number in self.numbers]
        if not words or len(set(words)) != len(words):
            raise CannotOpen(f"these numbers can't be told apart by name: {' '.join(sorted(words))}")
        self.term = self.with_each([number.word for number in self.numbers])
        built_in = [term for term in subterms(self.term) if is_number(term)]
        if built_in:
            raise CannotOpen(f"some numbers of the engine have no name: {' '.join(built_in)}")

    def number(self, hole, ranges):
        around = self.engine
        for at in hole.path[1:-1]:
            around = around[at]
        part = part_of(around)
        parameter = ranges.library.signature(part).names[hole.path[-1] - 1]
        return Number(hole.name, re.sub("[^a-z0-9]+", "_", hole.name), hole.today, hole.path[1:], *ranges.of(hole.name, part, parameter))

    def with_each(self, values):
        term = self.engine
        for number, value in zip(self.numbers, values):
            term = put_at(term, number.path, value)
        return term

    def renumbered(self):
        count = iter(range(1, len(self.numbers) + 1))
        return re.sub(r"(?<=[ (])\d+(?=[ )])", lambda _: str(next(count)), write(self.engine))


def names_opened(session):
    if session.problem != PROBLEM:
        return set()
    try:
        return {number.name for number in Opened(session.steps, session.library).numbers}
    except CannotOpen:
        return set()


class Written:
    def __init__(self, opened, as_logged):
        self.opened, self.numbers, self.as_logged = opened, opened.numbers, as_logged

    def problem(self):
        asked = {entry[0]: entry[1:] for entry in read_forms(PROBLEM.read_text())[0][1:]}
        (engine, sort), term = asked["params"][0], self.opened.term
        put_in = lambda facts: tuple(tuple(term if word == engine else word for word in fact) for fact in facts)
        ranges = [bound for number in self.numbers if number.asked for bound in self.bounds(number)]
        return ("problem",
                ("inputs", *asked["inputs"], *((number.word, "Nat") for number in self.numbers)),
                ("assume", *asked["assume"], *ranges),
                ("require", *put_in(asked["require"])),
                ("yield", term, sort),
                ("ensure", *asked["ensure"], ("same", "result", term)),
                ("promise", *asked["promise"]))

    def bounds(self, number):
        if number.range.least:
            yield "le", str(number.range.least), number.word
        yield "le", number.word, str(number.range.most)

    def lines(self, form, between="\n"):
        return between.join(form.format(n=number, place=at + 1, bytes=LIMITS + 4 * at) for at, number in enumerate(self.numbers))

    def numbers_source(self):
        checks = "".join(self.check(number) for number in self.numbers)
        return f"""ghost {{ from native.List use length }};

#[derive(Clone, Copy)]
pub struct Numbers {{
{self.lines("    pub {n.word}: u32,")}
}}

#[total]
pub fn outside(n: &Numbers) -> &'static [u8]
    ensures {{ length result.now ≡ 0 → specs.In_range n.now }}
{{
{checks}    b""
}}

#[total]
pub fn in_range(n: &Numbers) -> bool
    ensures {{ result ≡ true → specs.In_range n.now }}
{{
    outside(n).is_empty()
}}
"""

    def check(self, number):
        wrong = [f"n.{number.word} < {number.range.least}"] if number.range.least else []
        wrong += [f"{number.range.most} < n.{number.word}"] if number.range.most < LARGEST_NUMBER else []
        said = f"{number.name} has to be from {number.range.least} to {number.range.most}"
        return f'    if {" || ".join(wrong)} {{ return b"{said}\\n"; }}\n' if wrong else ""

    def uses(self, *terms):
        parts = sorted(set(re.findall(r"[( ]([a-z0-9_]+)\.", " ".join(map(write, terms)))))
        return "".join(f"use Rattle.{part}.specs as {part}\n" for part in parts)

    def numbers_statement(self):
        term = self.opened.with_each([f"n.{number.word}" for number in self.numbers])
        ranges = "\n".join(f"  pub {number.word} : {self.within(number)}" for number in self.numbers if number.asked)
        return f"""mod Opened where
{self.uses(self.opened.engine)}from Rattle.admits.types use opened-Numbers as Numbers
{SORTS}from Prim.Native.Nat use ℕ, ◌≤◌

pub record In_range (n : Numbers) : Type 0 where
{ranges}

abbrev pub opened : Dialect → Ground → Book → Menu → Numbers → Component (Either Client Handle)
opened dialect ground book menu n = {write(term)}
"""

    def same_statement(self):
        given = "(dialect : Dialect) (ground : Ground) (book : Book) (menu : Menu)"
        opened = "opened dialect ground book menu"
        return f"""{self.uses(self.opened.engine, self.as_logged)}from Rattle.admits.specs use opened
{SORTS}from std.Path use ◌≡◌, refl

pub as_in_the_log : {given} → {opened} (record {{ {self.lines("{n.word} = {n.today}", "; ")} }}) ≡
    {write(self.as_logged)}
as_in_the_log _ _ _ _ = refl

pub each_in_its_place : {given} → {opened} (record {{ {self.lines("{n.word} = {place}", "; ")} }}) ≡
    {self.opened.renumbered()}
each_in_its_place _ _ _ _ = refl
"""

    def within(self, number):
        most = f"n.{number.word} ≤ {number.range.most}"
        return f"({number.range.least} ≤ n.{number.word}) × ({most})" if number.range.least else most

    def frame_source(self):
        size = LIMITS + 4 * len(self.numbers)
        return f"""use admits::Numbers;
use component::{{Component, Either}};
use contract::Ground;
use conversing::Menu;
use crate::start::word;
use selected_engine::selected_engine;
use serving::{{Client, Handle}};
use talk::Dialect;
use welcome::Book;

ghost {{ from native.List use length }};

pub const BYTES: usize = {size};

#[total]
pub fn complete(said: &Vec<u8>) -> bool
    ensures {{ result ≡ true → length said.now ≡ specs.frame }}
{{
    said.len() == {size}
}}

#[total]
pub fn handed(said: &Vec<u8>) -> Numbers
    ensures {{ result ≡ specs.handed said.now }}
{{
    Numbers {{ {self.lines("{n.word}: word(said, {bytes})", ", ")} }}
}}

#[total]
pub fn engine<level l>(dialect: Dialect, ground: Ground, book: Book, menu: Menu, n: Numbers) -> impl Component<l, Either<Client, Handle>> + Drop<l>
where
    l >= 1,
    logic l
    requires {{ specs.Sound dialect × specs.Fitting dialect ground book menu n }}
    ensures {{ specs.Promised dialect ground book menu n (result-Component.meaning result) }}
{{
    selected_engine(dialect, ground, book, menu, {self.lines("n.{n.word} as u64", ", ")})
}}
"""

    def frame_statement(self):
        return f"""mod Opened where
from Rattle.admits.types use opened-Numbers as Numbers
from Rattle.worker.specs.Start use word
from Prim.Native.Nat use ℕ
from std.List use List

abbrev pub frame : ℕ
frame = {LIMITS + 4 * len(self.numbers)}

abbrev pub handed : List ℕ → Numbers
handed said = record {{ {self.lines("{n.word} = word said {bytes}", "; ")} }}
"""

    def write_to(self, out):
        shutil.copytree(FIRST / "opened/admits", out / "admits", dirs_exist_ok=True)
        for name, text in {
            "problem": write(self.problem()) + "\n",
            "log": write(("log", *self.opened.steps)) + "\n",
            "numbers.json": json.dumps({"numbers": [number.name for number in self.numbers],
                                        "ranges": {number.name: [number.range.least, number.range.most] for number in self.numbers}}, indent=1) + "\n",
            "today.json": json.dumps({number.name: int(number.today) for number in self.numbers}, indent=1) + "\n",
            "admits/src/opened.rt": self.numbers_source(),
            "admits/specs/Opened.antt": self.numbers_statement(),
            "same/src/lib.rt": '#![targets("x86_64-linux")]\n',
            "same/specs/Lib.antt": self.same_statement(),
            "worker/src/opened.rt": self.frame_source(),
            "worker/specs/Opened.antt": self.frame_statement(),
        }.items():
            path = out / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("opened LOG DIRECTORY")
    log, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    os.environ.update(EVOLVE_SDK_DIR=os.path.realpath(os.environ["RATTLE_SDK"]), EVOLVE_HOST=str(ROOT), LC_ALL="C.UTF-8")
    as_logged = [step[2] for step in read_forms(log.read_text())[0][1:] if step[0] == "bind"]
    with tempfile.TemporaryDirectory() as work:
        library = Library()
        session = Session(Evolve(Path(work), int(os.environ.get("CLOCK", 300))), library, log, PROBLEM, int(os.environ.get("DEPTH", 40)))
        opened = Opened(session.steps, library)
    Written(opened, as_logged[0]).write_to(out)
    shutil.copyfile(log, out / "made_from")


if __name__ == "__main__":
    main()
