import sys
from dataclasses import dataclass
from pathlib import Path

from .forms import subterms, swap, write
from .handed import OpenEngine

BACK = "open_back"
JOINED = "joint.together"
DIALECT = "guard_ground.small_dialect"
GROUND = "ground"
MEMORY = "memory"
SORT = ("component.Component", ("component.Either", "serving.Handle", "packing.Channel"))

SOURCE = """use component::{{Component, Either}};
{uses}use {back}::{back};
use open_numbers::Numbers;
use packing::Channel;
use serving::Handle;

pub const BYTES: usize = {size};

#[total]
fn word(bytes: &Vec<u8>, i: usize) -> u32 {{
    if i > 65536 || bytes.len() < i + 4 {{ return 0; }}
    u32::from_le_bytes([bytes[i], bytes[i + 1], bytes[i + 2], bytes[i + 3]])
}}

#[total]
pub fn numbers(said: &Vec<u8>) -> Numbers {{
    Numbers {{ {fields} }}
}}

#[total]
fn back<level l>(n: &Numbers, seats: usize) -> impl Component<l, Either<Handle, Channel>> + Drop<l>
where
    l >= 1,
    logic l
    requires {{ specs.In_range n.now × (0 < seats) }}
{{
    {back}(ground_with(seats), {handed})
}}

{storing}#[total]
pub fn play(n: &Numbers, draw: &Vec<u8>) -> Vec<u8>
    requires {{ specs.In_range n.now }}
{{
    played_by({backs}, draw)
}}
"""

STORING = """#[total]
fn back_storing<level l>(n: &Numbers) -> impl Component<l, Either<Handle, Channel>> + Drop<l>
where
    l >= 1,
    logic l
    requires {{ specs.In_range n.now }}
{{
    {back}(ground_storing(SEATS), {handed})
}}

"""


@dataclass
class Play:
    package: str
    seats: tuple
    promise: str
    memory: tuple = ()
    stores: bool = False

    def source(self, handed):
        grounds = "{ground_storing, ground_with}" if self.stores else "ground_with"
        backs = [f"back(n, {seats})" for seats in self.seats] + ["back_storing(n)"] * self.stores
        return dict(uses=f"use guard_ground::{grounds};\nuse guard_play::SEATS;\nuse {self.package}::played_by;\n", backs=", ".join(backs),
                    storing=STORING.format(back=BACK, handed=handed) if self.stores else "")


ALONE = Play("guard_play", ("SEATS", "1", *["SEATS"] * 10), "contract.Always_backs_within", stores=True)
SHARING = Play("guard_pool", ("SEATS", "1", *["SEATS"] * 22), "shared_memory.Always_backs_sharing", (("shared_memory.only", "guard_pool.small_memory"),))


class OpenBack:
    def __init__(self, problem, log):
        engine = OpenEngine(problem, log)
        self.numbers = engine.inputs
        self.others = {name for name, _ in engine.asked["inputs"] + engine.asked.get("params", ())} - set(self.numbers)
        self.assumed = [fact for fact in engine.asked["assume"] if self.is_about_numbers(fact)]
        if engine.term[0] != JOINED:
            raise SystemExit(f"the engine is not a front and a back put together by {JOINED}")
        self.back = engine.term[-1]
        self.play = SHARING if MEMORY in subterms(self.back) else ALONE
        self.steps = [self.small(step) for step in engine.steps if step[0] == "state" and self.is_about_numbers(step, {GROUND, MEMORY})]

    def small(self, term):
        return swap(term, MEMORY, "guard_pool.small_memory")

    def is_about_numbers(self, fact, known=frozenset()):
        named = {term for term in subterms(fact) if isinstance(term, str)}
        return bool(named & set(self.numbers)) and not named & (self.others - known)

    def problem(self):
        return ("problem",
                ("inputs", (GROUND, "contract.Ground"), *((name, "Nat") for name in self.numbers)),
                ("assume", ("contract.Told", DIALECT, GROUND), ("guessing.Alone", GROUND), *self.assumed),
                ("params", ("back", SORT)),
                ("require", (self.play.promise, DIALECT, GROUND, *self.play.memory, "back")),
                ("yield", "back", SORT),
                ("promise", "total"))

    def source(self):
        fields = ", ".join(f"{name}: word(said, {4 * at})" for at, name in enumerate(self.numbers))
        handed = ", ".join(f"n.{name} as u64" for name in self.numbers)
        return SOURCE.format(back=BACK, size=4 * len(self.numbers), fields=fields, handed=handed, **self.play.source(handed))


def main():
    problem, log, out = map(Path, sys.argv[1:])
    found = OpenBack(problem, log)
    (out / "problem").write_text(write(found.problem()) + "\n")
    (out / "log").write_text(write(("log", *found.steps, ("bind", "back", found.small(found.back)))) + "\n")
    (out / "numbers.rt").write_text(found.source())


if __name__ == "__main__":
    main()
