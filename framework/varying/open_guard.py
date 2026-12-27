import sys
from pathlib import Path

from .forms import subterms, swap, write
from .handed import OpenEngine

BACK = "open_back"
JOINED = "joint.together"
DIALECT = "guard_ground.small_dialect"
SORT = ("component.Component", ("component.Either", "serving.Handle", "packing.Channel"))

SOURCE = """use component::{{Component, Either}};
use guard_ground::{{ground_storing, ground_with}};
use guard_play::{{SEATS, played_by}};
use {back}::{back};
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

#[total]
fn back_storing<level l>(n: &Numbers) -> impl Component<l, Either<Handle, Channel>> + Drop<l>
where
    l >= 1,
    logic l
    requires {{ specs.In_range n.now }}
{{
    {back}(ground_storing(SEATS), {handed})
}}

#[total]
pub fn play(n: &Numbers, draw: &Vec<u8>) -> Vec<u8>
    requires {{ specs.In_range n.now }}
{{
    played_by(back(n, SEATS), back(n, 1), back(n, SEATS), back(n, SEATS), back(n, SEATS), back(n, SEATS), back(n, SEATS), back_storing(n), draw)
}}
"""


class OpenBack:
    def __init__(self, problem, log):
        engine = OpenEngine(problem, log)
        self.numbers = engine.inputs
        self.others = {name for name, _ in engine.asked["inputs"] + engine.asked.get("params", ())} - set(self.numbers)
        self.assumed = [fact for fact in engine.asked["assume"] if self.is_about_numbers(fact)]
        if engine.term[0] != JOINED:
            raise SystemExit(f"the engine is not a front and a back put together by {JOINED}")
        self.back = engine.term[-1]
        self.steps = [swap(step, "dialect", DIALECT) for step in engine.steps
                      if step[0] == "state" and not (self.others - {"dialect", "ground"}) & set(filter(lambda term: isinstance(term, str), subterms(step)))]

    def is_about_numbers(self, fact):
        named = {term for term in subterms(fact) if isinstance(term, str)}
        return bool(named & set(self.numbers)) and not named & self.others

    def problem(self):
        return ("problem",
                ("inputs", ("ground", "contract.Ground"), *((name, "Nat") for name in self.numbers)),
                ("assume", ("contract.Told", DIALECT, "ground"), ("guessing.Alone", "ground"), *self.assumed),
                ("require", ("contract.Always_backs_within", DIALECT, "ground", self.back)),
                ("yield", self.back, SORT),
                ("promise", "total"))

    def source(self):
        fields = ", ".join(f"{name}: word(said, {4 * at})" for at, name in enumerate(self.numbers))
        handed = ", ".join(f"n.{name} as u64" for name in self.numbers)
        return SOURCE.format(back=BACK, size=4 * len(self.numbers), fields=fields, handed=handed)


def main():
    problem, log, out = map(Path, sys.argv[1:])
    found = OpenBack(problem, log)
    (out / "problem").write_text(write(found.problem()) + "\n")
    (out / "log").write_text(write(("log", *found.steps)) + "\n")
    (out / "numbers.rt").write_text(found.source())


if __name__ == "__main__":
    main()
