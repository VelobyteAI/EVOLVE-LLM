from dataclasses import dataclass
import re
import sys

from .evolve import ROOT
from .forms import read_forms, subterms, write
from .library import Library, folder_of, packages

SHELF = "library/engine"
PROOFS = """from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from Rattle.core.specs.Lemmas.Auto use with_elements
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (with_elements, append-nil, append_assoc)
"""


CHOOSERS = "picked_"


class NoChooser(Exception):
    pass


def chooses(package):
    """What a chooser does. It is said here for all of them, since they are all made here and differ only in the kind of part"""
    return (f"`{package} pick one other` is `one` where `pick` is 0 and `other` where it is 1. It asks only the one picked and changes nothing in its answers. "
            "Both parts are in the program, and the number is all that differs, so one proved build can play either. An engine that needs just one of them does without this.")


class Interface:
    """What a kind of part has to answer, read from the trait that declares it"""

    def __init__(self, package, name):
        self.package, self.name = package, name
        text = "\n".join(path.read_text() for path in sorted((folder_of(package) / "src").rglob("*.rt")))
        found = re.search(rf"^pub trait {name}<level l(?:, (\w+))?> where l >= 1, logic l \{{\n(.*?)^\}}", text, re.M | re.S)
        if not found:
            raise NoChooser(f"{package} declares no trait {name} over a level")
        self.given, body = found.groups()
        ghosts = re.findall(r"^ +ghost (\w+):", body, re.M)
        self.methods = re.findall(r"^    fn (\w+)\((&(?:mut )?self)(?:, )?([^)]*)\)(?: -> ([^\n;]+))?", body, re.M)
        if ghosts != ["meaning"] or len(self.methods) != len(re.findall(r"^ *(?:#\[.*\] *)?fn ", body, re.M)):
            raise NoChooser(f"the trait {package}::{name} has a method or a ghost member of another form than a chooser can pass on")
        self.types = self.from_crates(text)

    def from_crates(self, text):
        words = {word for _, _, taken, given in self.methods for word in re.findall(r"\b[A-Z]\w*", f"{taken} {given}")} - {"Vec", "Option", "Self", "Box", self.given}
        crates = {}
        for crate, names in re.findall(r"^use (\w+)::(?:\{([^}]*)\}|\w+);", text, re.M):
            for name in re.split(r", *", names):
                crates.setdefault(name.strip(), crate)
        for crate, name in re.findall(r"^use (\w+)::(\w+);", text, re.M):
            crates.setdefault(name, crate)
        own = set(re.findall(r"^pub (?:struct|enum|type) (\w+)", text, re.M))
        return {(self.package if word in own else crates[word], word) for word in words}


@dataclass(frozen=True, order=True)
class Fact:
    """A property that a package defines for parts of a sort. It may take more before the part, such as the memory that is shared"""
    package: str
    name: str
    given: tuple = ()

    @property
    def names(self):
        return [f"given{at}" for at in range(1, len(self.given) + 1)]

    def of(self, term):
        return f"({' '.join([f'{self.package}.{self.name}', *self.names, term])})"

    def stated(self, term):
        return " ".join([self.name, *self.names, term])


def facts_about(sort, library):
    for package in packages():
        for entry in library.entries(package):
            if entry[0] == "mean" and entry[2] == ():
                given, says = [], library.qualified(entry[3], package)
                while says[0] == "fn" and says[1] != sort and isinstance(says[1], str):
                    given.append(says[1])
                    says = says[2]
                if says == ("fn", sort, "Prop"):
                    yield Fact(package, entry[1], tuple(given))


def home_of(sort):
    """The module that has this sort in the specs: a struct lies with the types of its crate"""
    package, name = sort.split(".")
    declared = any(re.search(rf"^pub (?:struct|enum) {name}\b", path.read_text(), re.M) for path in (folder_of(package) / "src").rglob("*.rt"))
    return package, "types" if declared else "specs", name


class Chooser:
    def __init__(self, sort, library):
        kind, *given = (sort,) if isinstance(sort, str) else sort
        if not all(isinstance(each, str) and "." in each for each in (kind, *given)):
            raise NoChooser(f"{write(sort)} is no kind of part with a trait and a plain type")
        self.sort, (package, name) = sort, kind.split(".")
        self.kind, self.given = Interface(package, name), [each.split(".") for each in given]
        if bool(self.kind.given) != (len(given) == 1):
            raise NoChooser(f"{write(sort)} is not a whole kind of part")
        self.name = CHOOSERS + "_".join([name.lower(), *(each.lower() for _, each in self.given)])
        self.facts = sorted(facts_about(sort, library))
        if not self.facts:
            raise NoChooser(f"no package defines a property of {write(sort)}")

    @property
    def meaning(self):
        return " ".join([self.kind.name, *(name for _, name in self.given)])

    def bound(self):
        return f"{self.kind.name}<{', '.join(['l', *(name for _, name in self.given)])}>"

    def package(self):
        sort = write(self.sort)
        named = {"component", "picking", self.kind.package, *(package for package, _ in self.kind.types), *(package for package, _ in self.given), *(fact.package for fact in self.facts),
                 *(each.split(".")[0] for fact in self.facts for each in fact.given if "." in each)}
        parts = f"(pick Nat) (one {sort}) (other {sort})"
        taken = f"({parts})"
        term = f"({self.name} pick one other)"
        lines = [f"(package {self.name}", f"  (use {' '.join(sorted(named))})", f"  (mean {self.name} () (fn Nat (fn {sort} (fn {sort} {sort}))))"]
        for fact in self.facts:
            before = "".join(f"({name} {each}) " for name, each in zip(fact.names, fact.given))
            lines.append(f"  (know {self.holds(fact)} ({before}{parts}) ((picking.Pick pick) {fact.of('one')} {fact.of('other')}) ({fact.of(term)}))")
        lines += [f"  (impl {self.name}_open {taken} ((picking.Pick pick)) {term} {sort} total))"]
        return "\n".join(lines) + "\n"

    def holds(self, fact):
        return f"{self.name}_{fact.name.lower()}"

    def specs(self):
        kind = self.meaning if not self.given else f"({self.meaning})"
        uses = {(self.kind.package, "specs", self.kind.name), *((package, "specs", name) for package, name in self.given), *((fact.package, "specs", fact.name) for fact in self.facts),
                *(home_of(each) for fact in self.facts for each in fact.given if each != "Nat")}
        crates = {}
        for package, module, name in sorted(uses):
            crates.setdefault((package, module), []).append(name)
        lines = [f"from Rattle.{package}.{module} use {', '.join(names)}" for (package, module), names in crates.items()]
        lines += ["pub from Rattle.picking.specs use Pick", "from Prim.Native.Nat use ℕ", "from native.Bool use eqb", "from std.Bool use Bool, cond, false, true", "from std.Logic use ◌⊎◌, inl, inr", "",
                  f"abbrev pub either_way : {{A B : Type 0}} → (A → {self.meaning}) → (B → {self.meaning}) → A ⊎ B → {self.meaning}",
                  "either_way one other (inl a) = one a", "either_way one other (inr b) = other b", "",
                  f"abbrev pub {self.name} : ℕ → {self.meaning} → {self.meaning} → {self.meaning}", f"{self.name} pick one other = cond (eqb pick 0) one other"]
        for fact in self.facts:
            before = "".join(f"({name} : {each.replace('Nat', 'ℕ').split('.')[-1]}) " for name, each in zip(fact.names, fact.given))
            lines += ["", f"pub {self.holds(fact)} : {before}(pick : ℕ) (one other : {self.meaning}) → Pick pick → {fact.stated('one')} → {fact.stated('other')} → {fact.stated(f'({self.name} pick one other)')}",
                      f"{' '.join([self.holds(fact), *fact.names])} pick one other _ first second = go (eqb pick 0)", "  where", f"    go : (b : Bool) → {fact.stated('(cond b one other)')}", "    go true = first", "    go false = second"]
        return "\n".join(lines) + "\n"

    def source(self):
        crates = {"component": {"Either"}, self.kind.package: {self.kind.name}}
        for package, name in (*self.kind.types, *self.given):
            crates.setdefault(package, set()).add(name)
        uses = "\n".join(f"use {package}::{{{', '.join(sorted(names))}}};" if len(names) > 1 else f"use {package}::{min(names)};" for package, names in sorted(crates.items()))
        trait, open_ = self.bound(), f"{self.name}_open"
        return f"""#![targets("x86_64-linux")]
#![never_panics]

{uses}

#[derive(Drop)]
struct Picked<A, B> {{
    way: Either<A, B>,
}}

impl<level l, A: {trait}, B: {trait}> {trait} for Picked<A, B>
where
    l >= 1,
{{
    ghost meaning = {{ λ it. specs.either_way (λ one. A-{self.kind.name}.meaning one) (λ other. B-{self.kind.name}.meaning other) it.way }};
{"".join(self.method(*method) for method in self.kind.methods)}}}

#[total]
pub fn {open_}<level l, A: {trait} + Drop<l>, B: {trait} + Drop<l>>(pick: u64, one: A, other: B) -> impl {trait} + Drop<l>
where
    l >= 1,
    logic l
    requires {{ specs.Pick pick }}
    ensures {{ result-{self.kind.name}.meaning result ≡ specs.{self.name} pick (A-{self.kind.name}.meaning one) (B-{self.kind.name}.meaning other) }}
{{
    if pick == 0 {{ Picked {{ way: Either::Left(one) }} }} else {{ Picked {{ way: Either::Right(other) }} }}
}}
"""

    def method(self, name, own, taken, given):
        if self.given:
            taken, given = (re.sub(rf"\b{self.kind.given}\b", self.given[0][1], text) for text in (taken, given))
        words = ", ".join(re.findall(r"(\w+):", taken))
        way = "&mut self.way" if "mut" in own else "&self.way"
        gives = f" -> {given}" if given else ""
        return f"""
    #[total]
    fn {name}({own}{', ' if taken else ''}{taken}){gives} {{
        match {way} {{
            Either::Left(one) => one.{name}({words}),
            Either::Right(other) => other.{name}({words}),
        }}
    }}
"""

    def files(self):
        return {f"{self.name}/{path}": text for path, text in
                {"package.evolve": self.package(), "specs/Lib.antt": self.specs(), "proofs/Lib.antt": PROOFS, "src/lib.rt": self.source()}.items()}


def put(files, shelf):
    for path, text in files.items():
        if (shelf / path).exists():
            raise SystemExit(f"{shelf / path} is there already")
        (shelf / path).parent.mkdir(parents=True, exist_ok=True)
        (shelf / path).write_text(text)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("chooser SORT     such as coming_in.Coming or '(scoring.Score scoring.Asked)'")
    try:
        files = Chooser(read_forms(sys.argv[1])[0], Library()).files()
    except NoChooser as why:
        raise SystemExit(str(why))
    put(files, ROOT / SHELF)
    print("\n".join(files))


if __name__ == "__main__":
    main()
