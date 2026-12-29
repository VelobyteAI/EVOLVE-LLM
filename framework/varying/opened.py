import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .built_for import FIRST, engine_of
from .evolve import ROOT, Evolve
from .forms import is_number, part_of, put_at, read_forms, subterms, swap, write
from .handed import LARGEST_NUMBER
from .library import Library
from .selection import Selection, short_name

HANDED = {"dialect": "Dialect", "ground": "Ground", "memory": "Memory", "book": "Book", "menu": "Menu"}
ALWAYS = ("dialect", "ground", "book", "menu")
GROUP = 32
BRANCH = 8
PICK = "picking.Pick"
LIMITS = int(re.search(r"^limits_size = (\d+)$", (FIRST / "worker/specs/Start.antt").read_text(), re.M)[1])

SORTS = """from Rattle.component.specs use Component, Either
from Rattle.contract.specs use Ground
from Rattle.conversing.types use Menu
from Rattle.ordinary.types use plain-Book as Book
from Rattle.serving.specs use Client, Dialect, Handle
"""


BY_ITSELF = """from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from Rattle.core.specs.Lemmas.Auto use auto, with_elements
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
"""


class CannotOpen(SystemExit):
    pass


class NoRange(Exception):
    pass


def whole(name, package):
    return name if "." in name else f"{package}.{name}"


def rules(library):
    for path in sorted((ROOT / "library/engine").glob("*/package.evolve")):
        for entry in library.entries(path.parent.name):
            if entry[0] == "know":
                yield path.parent.name, [name for name, _ in entry[2]], entry[2], entry[3], entry[4]


@dataclass
class Range:
    least: int
    most: int
    above: bool = False
    below: bool = False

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
    condition: str | None


class Ranges:
    def __init__(self, library):
        self.library, self.found = library, {}
        for package, names, taken, premises, facts in rules(library):
            if len(taken) == 1 and taken[0][1] == "Nat":
                self.read(package, names[0], premises, facts)

    def read(self, package, number, premises, facts):
        found = self.between(number, premises)
        for fact in facts if found else ():
            if len(fact) == 2 and fact[1] == number:
                condition = whole(fact[0], package)
                if condition not in self.found or self.found[condition].size < found.size:
                    self.found[condition] = found

    def between(self, number, premises):
        least, most, above, below = 0, None, False, False
        for premise in premises:
            if len(premise) != 3 or premise[0] not in ("le", "lt"):
                return None
            _, low, high = premise
            strict = premise[0] == "lt"
            if high == number and is_number(low):
                least, above = max((least, above), (int(low) + strict, strict))
            elif low == number and is_number(high):
                most, below = min((int(high) - strict, strict), (LARGEST_NUMBER, False) if most is None else (most, below))
            else:
                return None
        return Range(least, LARGEST_NUMBER if most is None else most, above, below)

    def of(self, name, part, number):
        premises = [premise for premise in self.library.signature(part).premises if number in subterms(premise)]
        if not premises:
            return Range(0, LARGEST_NUMBER), None
        if len(premises) > 1 or len(premises[0]) != 2:
            raise NoRange(f"{name} is bound to more than a range of its own: {' '.join(map(write, premises))}")
        condition = whole(premises[0][0], part.partition(".")[0])
        if condition not in self.found:
            raise NoRange(f"{name} has no range: no line in the library says for which numbers ({condition} {number}) holds")
        return self.found[condition], condition


class Asks:
    def __init__(self, library):
        self.found = {}
        for package, names, _, premises, facts in rules(library):
            asked = [premise for premise in premises if len(premise) == 2 and premise[1] in names]
            for term in subterms(facts) if asked else ():
                if not isinstance(term, str) and len(term) > 1 and isinstance(term[0], str) and set(term[1:]) <= set(names):
                    self.found.setdefault(whole(term[0], package), []).extend(
                        (at, whole(condition, package)) for condition, name in asked
                        for at, given in enumerate(term) if at and given == name)

    def of(self, term, words):
        if isinstance(term, str):
            return
        for part in term[1:]:
            yield from self.of(part, words)
        for at, condition in self.found.get(term[0], ()):
            if at < len(term) and not isinstance(term[at], str) and words & set(subterms(term[at])):
                yield "state", (condition, term[at])


def both(old, new):
    yield old, new
    if not isinstance(old, str):
        for pair in zip(old, new):
            yield from both(*pair)


class Opened:
    def __init__(self, steps, library, tied=()):
        if any(step[0] in ("name", "rewrite") for step in steps) or [step[0] for step in steps].count("bind") != 1:
            raise CannotOpen("only a log that writes one engine out in a single step can be opened")
        self.engine = next(step for step in steps if step[0] == "bind")[2]
        ranges, selection = Ranges(library), Selection([("bind", "engine", self.engine)], library)
        self.library, self.places = library, [hole for hole in selection.holes if not hole.is_number]
        found = [hole for hole in selection.holes if hole.is_number]
        self.numbers, self.closed, self.unproved = [], dict(tied), []
        for hole in found:
            if hole.name in self.closed:
                continue
            try:
                self.numbers.append(self.number(hole, ranges))
            except NoRange as why:
                self.closed[hole.name] = str(why)
        fixed = {hole.today for hole in found if hole.name in self.closed}
        words = [number.word for number in self.numbers]
        if not words or len(set(words)) != len(words):
            raise CannotOpen("; ".join(self.closed.values()) if self.closed and not words else f"these numbers can't be told apart by name: {' '.join(sorted(words))}")
        self.term = self.with_each([number.word for number in self.numbers])
        self.conditions = [("state", (number.condition, number.word)) for number in self.numbers if number.condition]
        self.kept = [(*step[:2], self.term) if step[0] == "bind" else step for step in steps
                     if step[0] in ("bind", "pick") or not any(map(is_number, subterms(step)))]
        self.parts = list(dict.fromkeys([*Asks(library).of(self.term, {*words, *fixed}), *self.stated(steps)]))
        built_in = [term for term in subterms(self.term) if is_number(term) and term not in fixed]
        if built_in:
            raise CannotOpen(f"some numbers of the engine have no name: {' '.join(built_in)}")

    def steps(self, evolve, problem):
        said = evolve.verdicts(problem, [*self.conditions, *self.parts])[len(self.conditions):]
        self.unproved = [part[1] for part, holds in zip(self.parts, said) if not holds]
        return [*self.conditions, *(part for part, holds in zip(self.parts, said) if holds), *self.kept]

    def stated(self, steps):
        """What the log states of parts that hold numbers, said of the same parts with their numbers open"""
        pairs = [(old, new) for old, new in both(self.engine, self.term) if old != new and not isinstance(old, str)]
        for step in steps:
            if step[0] == "state" and any(map(is_number, subterms(step))):
                for old, new in pairs:
                    if old in set(subterms(step)):
                        step = swap(step, old, new)
                if not any(map(is_number, subterms(step))):
                    yield step

    def ties(self, evolve, problem):
        """The numbers that EVOLVE proves something of only while two of them are the same, with the reason. Without any, what it lacks is told"""
        said = evolve.answers(problem, [("ask", "lacking", atom) for atom in self.unproved]) if self.unproved else []
        gaps = list(dict.fromkeys(gap[1] for answer in said for gap in answer[1:] if gap[0] == "gap"))
        named = {number.word: number.name for number in self.numbers}
        for gap in gaps:
            own = [word for word in gap[1:] if word in named]
            pairs = [(one, other) for one in own for other in dict.fromkeys(subterms(gap)) if other in named and other != one]
            said = evolve.answers(problem, [("ask", "lacking", swap(gap, other, one)) for one, other in pairs]) if pairs else []
            for (one, other), answer in zip(pairs, said):
                if answer == ("lacking", "nothing"):
                    return {named[one]: self.tie(gap, named[other]), named[other]: self.tie(gap, named[one])}
        raise CannotOpen("EVOLVE does not prove this engine for all of its numbers. " + ("; ".join(map(self.told, gaps)) or "It names nothing that is missing"))

    def tie(self, gap, other):
        return f"it is tied to {other}: {gap[0]} is proved only while both are the same"

    def told(self, gap):
        named = {number.word: number.name for number in self.numbers}
        numbers = [named[word] for word in dict.fromkeys(subterms(gap)) if word in named]
        parts = dict.fromkeys(short_name(term) for term in gap[1:] if part_of(term))
        return f"{gap[0]} is not proved of {', '.join(parts) or 'the engine'} with the numbers {', '.join(numbers) or 'it has'}"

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

    def choices(self):
        picks = {number.path: number.name for number in self.numbers}
        inside = {hole.path[1:] for hole in self.places if self.pick_of(self.at(hole.path[1:-1])) is not None}
        return {hole.name: self.leaves(hole.path[1:], picks) for hole in self.places
                if hole.path[1:] not in inside and self.pick_of(self.at(hole.path[1:])) is not None}

    def leaves(self, path, picks):
        term = self.at(path)
        at = self.pick_of(term)
        if at is None:
            within = [name for where, name in picks.items() if where[:len(path)] == path]
            places = [hole.name for hole in self.places if len(hole.path) - 1 > len(path) and hole.path[1:len(path) + 1] == path
                      and self.pick_of(self.at(hole.path[1:])) is not None and self.pick_of(self.at(hole.path[1:-1])) is None]
            return {short_name(term): {"picks": {}, "numbers": within, "places": places}}
        found, sides = {}, [side for side in range(1, len(term)) if side != at]
        for value, side in enumerate(sides):
            for name, leaf in self.leaves((*path, side), picks).items():
                if name in found:
                    raise CannotOpen(f"a choice holds {name} twice")
                found[name] = dict(leaf, picks={picks[(*path, at)]: value, **leaf["picks"]})
        return found

    def at(self, path):
        term = self.engine
        for step in path:
            term = term[step]
        return term

    def pick_of(self, term):
        if isinstance(term, str) or not part_of(term):
            return None
        signature = self.library.signature(part_of(term))
        found = [at for at, name in enumerate(signature.names, 1) if (PICK, name) in signature.premises] if signature else []
        return found[0] if found else None

    def renumbered(self):
        return write(self.with_each([str(place) for place in range(1, len(self.numbers) + 1)]))


class Asked:
    def __init__(self, problem):
        self.path, self.name = problem, problem.name
        self.parts = {entry[0]: entry[1:] for entry in read_forms(problem.read_text())[0][1:]}
        if not (FIRST / "admits" / self.name).is_dir():
            raise CannotOpen(f"nothing in framework/first/admits checks at the start what {self.name} assumes")
        self.inputs = [name for name, _ in self.parts["inputs"]]
        if self.inputs != [name for name in HANDED if name in (*ALWAYS, *self.inputs)]:
            raise CannotOpen(f"{self.name} takes {', '.join(self.inputs)}, and a worker with open numbers hands over {', '.join(HANDED)}, where all but {', '.join(ALWAYS)} may be left out")
        if len(self.parts.get("params", ())) != 1:
            raise CannotOpen(f"{self.name} has to leave the engine open and nothing else")


def names_opened(session):
    try:
        return Asked(session.problem) and {number.name for number in Opened(session.steps, session.library).numbers}
    except CannotOpen:
        return set()


class Written:
    def __init__(self, asked, opened, as_logged):
        self.asked, self.opened, self.numbers, self.as_logged = asked, opened, opened.numbers, as_logged

    def problem(self):
        parts = self.asked.parts
        ranges = [bound for number in self.numbers if number.condition for bound in self.bounds(number)]
        return ("problem",
                ("inputs", *parts["inputs"], *((number.word, "Nat") for number in self.numbers)),
                ("params", *parts["params"]),
                ("assume", *parts["assume"], *ranges),
                ("require", *parts["require"]),
                ("yield", *parts["yield"]),
                ("ensure", *parts["ensure"], ("same", "result", self.opened.term)),
                ("promise", *parts["promise"]))

    def bounds(self, number):
        if number.range.least:
            yield ("lt", str(number.range.least - 1), number.word) if number.range.above else ("le", str(number.range.least), number.word)
        yield ("lt", number.word, str(number.range.most + 1)) if number.range.below else ("le", number.word, str(number.range.most))

    def sorts(self):
        return SORTS + ("from Rattle.shared_memory.types use Memory\n" if "memory" in self.asked.inputs else "")

    def given(self, form):
        return "".join(form.format(name=name, sort=HANDED[name]) for name in self.asked.inputs)

    def lines(self, form, between="\n"):
        return between.join(form.format(n=number, place=at + 1, bytes=LIMITS + 4 * at) for at, number in enumerate(self.numbers))

    def numbers_source(self):
        *inner, (_, numbers, below) = self.groups()
        checked, asked = "".join(self.group_source(*group) for group in inner), self.checks(numbers, below)
        return f"""#![targets("x86_64-linux")]
#![never_panics]

ghost {{ from native.List use length }};

#[derive(Clone, Copy)]
pub struct Numbers {{
{self.lines("    pub {n.word}: u32,")}
}}
{checked}
#[total]
pub fn outside(n: &Numbers) -> &'static [u8]
    ensures {{ length result.now ≡ 0 → specs.In_range n.now }}
{{
{asked}    b""
}}

#[total]
pub fn in_range(n: &Numbers) -> bool
    ensures {{ result ≡ true → specs.In_range n.now }}
{{
    outside(n).is_empty()
}}
"""

    def groups(self):
        bound = [number for number in self.numbers if number.condition]
        made = [(str(at // GROUP), bound[at:at + GROUP], []) for at in range(0, len(bound), GROUP)]
        level = [name for name, _, _ in made]
        while len(level) > BRANCH:
            above = [(f"{level[at]}_to_{level[min(at + BRANCH, len(level)) - 1]}", [], level[at:at + BRANCH]) for at in range(0, len(level), BRANCH)]
            made, level = made + above, [name for name, _, _ in above]
        return [*made, ("", [], level)]

    def group_source(self, name, numbers, below):
        return f"""
#[total]
fn outside_{name}(n: &Numbers) -> &'static [u8]
    ensures {{ length result.now ≡ 0 → specs.In_range_{name} n.now }}
{{
{self.checks(numbers, below)}    b""
}}
"""

    def checks(self, numbers, below):
        return "".join(map(self.check, numbers)) + "".join(f"    let said = outside_{name}(n);\n    if !said.is_empty() {{ return said; }}\n" for name in below)

    def fields(self, numbers, below):
        return "".join([*(f"  pub {number.word} : {self.within(number)}\n" for number in numbers),
                        *(f"  pub group_{name} : In_range_{name} n\n" for name in below)])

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
        *inner, (_, numbers, below) = self.groups()
        ranges = self.fields(numbers, below)
        parts = "\n".join(f"pub record In_range_{name} (n : Numbers) : Type 0 where\n{self.fields(numbers, below)}" for name, numbers, below in inner)
        return f"""{self.uses(self.opened.engine)}from Rattle.open_numbers.types use Numbers
{self.sorts()}from Prim.Native.Nat use ℕ, ◌≤◌

{parts}
pub record In_range (n : Numbers) : Type 0 where
{ranges}

unfoldable pub opened : {self.given("{sort} → ")}Numbers → Component (Either Client Handle)
opened {self.given("{name} ")}n = {write(term)}
"""

    def same_statement(self):
        given = self.given("({name} : {sort}) ").strip()
        opened = "opened " + self.given("{name} ").strip()
        hidden = self.given("_ ").strip()
        return f"""{self.uses(self.opened.engine, self.as_logged)}from Rattle.open_numbers.specs use opened
{self.sorts()}from std.Path use ◌≡◌, refl

pub as_in_the_log : {given} → {opened} (record {{ {self.lines("{n.word} = {n.today}", "; ")} }}) ≡
    {write(self.as_logged)}
unfolding opened
as_in_the_log {hidden} = refl

pub each_in_its_place : {given} → {opened} (record {{ {self.lines("{n.word} = {place}", "; ")} }}) ≡
    {self.opened.renumbered()}
unfolding opened
each_in_its_place {hidden} = refl
"""

    def within(self, number):
        most = f"n.{number.word} ≤ {number.range.most}"
        return f"({number.range.least} ≤ n.{number.word}) × ({most})" if number.range.least else most

    def frame_source(self):
        size = LIMITS + 4 * len(self.numbers)
        memory = "use shared_memory::Memory;\n" if "memory" in self.asked.inputs else ""
        return f"""use component::{{Component, Either}};
use contract::Ground;
use conversing::Menu;
use crate::start::word;
use open_numbers::Numbers;
use selected_engine::selected_engine;
use serving::{{Client, Handle}};
use talk::Dialect;
use welcome::Book;
{memory}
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
pub fn engine<level l>({self.given("{name}: {sort}, ")}n: Numbers) -> impl Component<l, Either<Client, Handle>> + Drop<l>
where
    l >= 1,
    logic l
    requires {{ specs.Sound dialect × specs.Fitting {self.given("{name} ")}n × specs.Keeps dialect book }}
    ensures {{ specs.Runs {self.given("{name} ")}n (result-Component.meaning result) }}
{{
    selected_engine({self.given("{name}, ")}{self.lines("n.{n.word} as u64", ", ")})
}}

#[total]
pub fn engine_for<level l>({self.given("{name}: {sort}, ")}said: &Vec<u8>) -> impl Component<l, Either<Client, Handle>> + Drop<l>
where
    l >= 1,
    logic l
    requires {{ specs.Sound dialect × specs.Fitting {self.given("{name} ")}(specs.handed said.now) × specs.Keeps dialect book }}
    ensures {{ specs.Runs {self.given("{name} ")}(specs.handed said.now) (result-Component.meaning result) }}
{{
    engine({self.given("{name}, ")}handed(said))
}}
"""

    def frame_statement(self):
        return f"""mod Opened where
from Rattle.open_numbers.types use Numbers
from Rattle.worker.specs.Start use word
from Prim.Native.Nat use ℕ
from std.List use List

abbrev pub frame : ℕ
frame = {LIMITS + 4 * len(self.numbers)}

unfoldable pub handed : List ℕ → Numbers
handed said = record {{ {self.lines("{n.word} = word said {bytes}", "; ")} }}
"""

    def reading_proof(self):
        read = ["word", *(f"word-{at}" for at in range(2, len(self.numbers) + 1))]
        each = "; ".join(f"{number.word} = h.{word}.ensures.value i" for number, word in zip(self.numbers, read))
        return f"""from RattleGenerated.Prelude use ThisTarget
mod Reading ⦃this_target : ThisTarget⦄ where
from Rattle.worker.specs use handed
use Rattle.worker.crate.needs as needs

pub opened-handed-returns {{𝓁}} : needs.opened-handed-returns-goal {{𝓁}}
unfolding handed
opened-handed-returns h = λ i. record {{ {each} }}
"""

    def write_to(self, out, steps):
        for name, text in {
            "problem": write(self.problem()) + "\n",
            "made_for": f"{self.asked.name}\n",
            "log": write(("log", *steps)) + "\n",
            "numbers.json": json.dumps({"numbers": [number.name for number in self.numbers],
                                        "ranges": {number.name: [number.range.least, number.range.most] for number in self.numbers},
                                        "closed": self.opened.closed,
                                        "choices": self.opened.choices()}, indent=1) + "\n",
            "today.toml": "[numbers]\n" + "".join(f'"{number.name}" = {int(number.today)}\n' for number in self.numbers),
            "numbers/src/lib.rt": self.numbers_source(),
            "numbers/specs/Lib.antt": self.numbers_statement(),
            "numbers/proofs/Lib.antt": BY_ITSELF,
            "same/src/lib.rt": '#![targets("x86_64-linux")]\n',
            "same/specs/Lib.antt": self.same_statement(),
            "worker/src/opened.rt": self.frame_source(),
            "worker/specs/Opened.antt": self.frame_statement(),
            "worker/proofs/Reading.antt": self.reading_proof(),
        }.items():
            path = out / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("opened LOG DIRECTORY     FOR=PROBLEM CLOCK=300")
    log, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    os.environ.update(EVOLVE_SDK_DIR=os.path.realpath(os.environ["RATTLE_SDK"]), EVOLVE_HOST=str(ROOT), LC_ALL="C.UTF-8")
    engine = engine_of(log, os.environ.get("FOR"))
    asked, steps = Asked(engine.problem), read_forms(engine.text)[0][1:]
    with tempfile.TemporaryDirectory() as work:
        evolve = Evolve(Path(work), int(os.environ.get("CLOCK", 300)))
        if not evolve.standing(asked.path, [("log", *steps)]):
            raise CannotOpen(f"EVOLVE does not accept {engine} for {asked.name}: is it made for another problem?")
        written = read_forms(evolve.helper("written_out", text="\n".join(map(write, steps))))
        library, as_logged, tied = Library(), next(step[2] for step in steps if step[0] == "bind"), {}
        while True:
            opened = Opened(written, library, tied)
            made = Written(asked, opened, as_logged)
            problem = evolve.keep("problem", write(made.problem()))
            found = opened.steps(evolve, problem)
            if evolve.standing(problem, [("log", *found)]):
                break
            tied |= opened.ties(evolve, problem)
        made.write_to(out, found)
    (out / "made_from").write_text(engine.text)


if __name__ == "__main__":
    try:
        main()
    except CannotOpen as why:
        print(why, file=sys.stderr)
        sys.exit(3)
