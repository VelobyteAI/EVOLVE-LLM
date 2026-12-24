import sys
from pathlib import Path

from .forms import read_forms, subterms, swap, write

GAME = "played_open"
JOINED = "joint.together"

SOURCE = """use admits::Numbers;
use {game}::{game};
use untold::Untold;

pub const BYTES: usize = {size};

#[total]
fn word(bytes: &Vec<u8>, i: usize) -> u32 {{
    if i > 1024 || bytes.len() < i + 4 {{ return 0; }}
    u32::from_le_bytes([bytes[i], bytes[i + 1], bytes[i + 2], bytes[i + 3]])
}}

pub fn numbers(said: &Vec<u8>) -> Numbers {{
    Numbers {{ {fields} }}
}}

pub fn play(n: &Numbers, draw: Vec<u8>) -> Vec<u8>
    requires {{ specs.In_range n.now }}
{{
    let report = {game}({handed});
    Untold::bytes(&report)
}}
"""


class OpenGuard:
    def __init__(self, problem, log, game):
        asked = {entry[0]: entry[1:] for entry in read_forms(problem.read_text())[0][1:]}
        self.numbers = [name for name, sort in asked["inputs"] if sort == "Nat"]
        self.others = {name for name, _ in asked["inputs"] + asked["params"]} - set(self.numbers)
        self.assumed = [fact for fact in asked["assume"] if self.is_about_numbers(fact)]
        self.back = self.own_back(asked["yield"][0], log)
        self.game = read_forms(game.read_text())[0]

    def is_about_numbers(self, fact):
        named = set(term for term in subterms(fact) if isinstance(term, str))
        return bool(named & set(self.numbers)) and not named & self.others

    def own_back(self, engine, log):
        if engine[0] != JOINED:
            raise SystemExit(f"the engine is not a front and a back put together by {JOINED}")
        back = engine[-1]
        for step in read_forms(log.read_text())[0][1:]:
            if step[0] == "bind":
                back = swap(back, step[1], step[2])
        return swap(back, "ground", "own")

    def problem(self):
        entries = []
        for entry in self.game[1:]:
            if entry[0] == "inputs":
                entry += tuple((name, "Nat") for name in self.numbers)
            if entry[0] == "require":
                entries.append(("assume", *self.assumed))
            entries.append(entry)
        return ("problem", *entries)

    def log(self):
        ground = (("own", "contract.Ground"),)
        return ("log", ("name", "made", ground, self.back), ("state", ("guard_ground.Makes", "made"), ("own",)), ("bind", "back_for", "made"))

    def source(self):
        fields = ", ".join(f"{name}: word(said, {4 * at})" for at, name in enumerate(self.numbers))
        handed = ", ".join(["draw", *(f"n.{name} as u64" for name in self.numbers)])
        return SOURCE.format(game=GAME, size=4 * len(self.numbers), fields=fields, handed=handed)


def main():
    problem, log, game, out = map(Path, sys.argv[1:])
    guard = OpenGuard(problem, log, game)
    (out / "problem").write_text(write(guard.problem()) + "\n")
    (out / "log").write_text(write(guard.log()) + "\n")
    (out / "numbers.rt").write_text(guard.source())


if __name__ == "__main__":
    main()
