"""generate.py: writes src/main.rt, parts.txt and packages.txt for a few rules that could fall silent sooner, all inside evenly_cut 112 3."""
import re
from pathlib import Path
here = Path(__file__).resolve().parent
S = "self_suffix_open(4, 8, 2, 4096)"; C = "conf_lz_guesser_open(4, 8, 4, 128, 2, 4096)"
def second(gain, trial, often, tries, inner=S): return f"second_chance_open({gain}, {trial}, {often}, {tries}, {inner})"
T = second(100, 16, 64, 2)
L = "self_suffix_open(4, 16, 4, 4096)"; inners = {"today": T, "seat 3, worthwhile": f"worthwhile_open(150, 16, 64, {T})", "seat 4, both": f"worthwhile_open(150, 16, 64, {second(100, 16, 64, 2, C)})",
    "seat 1, conf_lz": second(100, 16, 64, 2, C), "seat 2, self_suffix 4 16 4": second(100, 16, 64, 2, L), "seat 8, gain 450, self_suffix 4 16 2": second(450, 16, 64, 2, "self_suffix_open(4, 16, 2, 4096)"),
    "gain 450, trial 8": second(450, 8, 64, 2), "conf_lz, gain 450, trial 8": second(450, 8, 64, 2, C)}
rows = [(f"{n} | {c}", t if c == "uncut" else f"evenly_cut_open({c}, 3, {t})") for n, t in inners.items() for c in ("112", "96", "uncut")]
terms = [t for _, t in rows]
owner = {"earning_all_open": "earning", "budget_trim_open": "budget_guesser", "budget_whole_open": "budget_guesser", "streak_budget_open": "streak_budget_guesser", "priority_budget_open": "priority_budget_guesser"}
openers = sorted({o for t in terms for o in re.findall(r"\w+_open", t)}); uses = {}
for o in openers: uses.setdefault(owner.get(o, o[:-5]), []).append(o)
code = []
for i, t in enumerate(terms): code.append(f"fn of_{i}(plays: usize, game: &Game, seats: usize, count: usize) -> Tally {{\n    let mut tally = none();\n    for _ in 0..plays {{ tally = play({t}, game, seats, count); }}\n    tally\n}}\n")
code.append("fn chosen(which: usize, plays: usize, game: &Game, seats: usize, count: usize) -> Tally {")
code += [f"    if which == {i} {{ return of_{i}(plays, game, seats, count); }}" for i in range(len(terms))] + ["    none()\n}"]
text = (here / "play.rt").read_text().replace("USES", "\n".join(f"use {p}::{{{', '.join(o)}}};" if len(o) > 1 else f"use {p}::{o[0]};" for p, o in sorted(uses.items()))).replace("PARTS", "\n".join(code))
(here / "src").mkdir(exist_ok=True); (here / "src/main.rt").write_text(text)
(here / "parts.txt").write_text("".join(f"{i}\t{n}\t{t}\n" for i, ((n, _), t) in enumerate(zip(rows, terms)))); (here / "packages.txt").write_text("\n".join(sorted(uses)) + "\n")
