"""generate.py: writes src/main.rt, parts.txt and packages.txt for a few rules that could fall silent sooner, all inside evenly_cut 112 3."""
import re
from pathlib import Path
here = Path(__file__).resolve().parent
S = "self_suffix_open(4, 8, 2, 4096)"; C = "conf_lz_guesser_open(4, 8, 4, 128, 2, 4096)"
def second(gain, trial, often, tries, inner=S): return f"second_chance_open({gain}, {trial}, {often}, {tries}, {inner})"
T = second(100, 16, 64, 2)
rows = [("today", T), ("trial 8", second(100, 8, 64, 2)), ("trial 4", second(100, 4, 64, 2)), ("trial 0", second(100, 0, 64, 2)), ("trial 0, often 16", second(100, 0, 16, 2)),
    ("often 256", second(100, 16, 256, 2)), ("trial 8, often 256", second(100, 8, 256, 2)), ("tries 1", second(100, 16, 64, 1)),
    ("gain 300", second(300, 16, 64, 2)), ("gain 450", second(450, 16, 64, 2)), ("gain 800", second(800, 16, 64, 2)), ("gain 300, trial 8", second(300, 8, 64, 2)), ("gain 450, trial 8", second(450, 8, 64, 2)), ("gain 450, trial 8, often 256", second(450, 8, 256, 2)),
    ("worthwhile 100 8 64", f"worthwhile_open(100, 8, 64, {S})"), ("worthwhile 150 round today", f"worthwhile_open(150, 16, 64, {T})"),
    ("earning_all 25 1 0 round today", f"earning_all_open(25, 1, 0, {T})"), ("earning_all 50 16 40 round today", f"earning_all_open(50, 16, 40, {T})"), ("earning 100 64 40 round today", f"earning_open(100, 64, 40, {T})"),
    ("budget_trim 64 40 8", f"budget_trim_open(64, 40, 8, {S})"), ("budget_trim 64 40 8 round today", f"budget_trim_open(64, 40, 8, {T})"), ("budget_trim 64 20 8 round today", f"budget_trim_open(64, 20, 8, {T})"),
    ("budget_whole 64 20 8 round today", f"budget_whole_open(64, 20, 8, {T})"), ("streak_budget 64 150 8 64 3", f"streak_budget_open(64, 150, 8, 64, 3, {S})"), ("priority_budget 64 85 40 8 round today", f"priority_budget_open(64, 85, 40, 8, {T})"),
    ("self_suffix 5 8 2", second(100, 16, 64, 2, "self_suffix_open(5, 8, 2, 4096)")), ("self_suffix 5 32 4", second(100, 16, 64, 2, "self_suffix_open(5, 32, 4, 4096)")),
    ("conf_lz 4 8 4 128 2", second(100, 16, 64, 2, C)), ("conf_lz, worthwhile 150 round today", f"worthwhile_open(150, 16, 64, {second(100, 16, 64, 2, C)})"),
    ("lz_suffix 3 32 8", second(100, 16, 64, 2, "lz_suffix_open(3, 32, 8, 4096)")), ("adaptive_order_corpus", second(100, 16, 64, 2, "adaptive_order_corpus_open(3, 5, 4, 12, 8, 60, 16, 256, 1, 256, 2, 32, 8192)")),
    ("conf_lz, gain 300, trial 8", second(300, 8, 64, 2, C)), ("conf_lz, gain 450, trial 8", second(450, 8, 64, 2, C)), ("self_suffix 4 16 4", second(100, 16, 64, 2, "self_suffix_open(4, 16, 4, 4096)")),
    ("second_chance 150 round today", f"second_chance_open(150, 16, 64, 2, {T})"), ("self_suffix 5 32 4, gain 450, trial 8", second(450, 8, 64, 2, "self_suffix_open(5, 32, 4, 4096)")),
    ("no evenly_cut", None)]
terms = [T if t is None else f"evenly_cut_open(112, 3, {t})" for _, t in rows]
owner = {"earning_all_open": "earning", "budget_trim_open": "budget_guesser", "budget_whole_open": "budget_guesser", "streak_budget_open": "streak_budget_guesser", "priority_budget_open": "priority_budget_guesser"}
for name in ("today", "gain 450, trial 8", "conf_lz 4 8 4 128 2", "conf_lz, gain 450, trial 8", "self_suffix 4 16 4", "worthwhile 150 round today", "conf_lz, worthwhile 150 round today"):
    inner = dict(rows)[name]
    for total in (32, 80, 96): rows.append((f"cut {total}: {name}", inner)); terms.append(f"evenly_cut_open({total}, 3, {inner})")
openers = sorted({o for t in terms for o in re.findall(r"\w+_open", t)}); uses = {}
for o in openers: uses.setdefault(owner.get(o, o[:-5]), []).append(o)
code = []
for i, t in enumerate(terms): code.append(f"fn of_{i}(plays: usize, game: &Game, seats: usize, count: usize) -> Tally {{\n    let mut tally = none();\n    for _ in 0..plays {{ tally = play({t}, game, seats, count); }}\n    tally\n}}\n")
code.append("fn chosen(which: usize, plays: usize, game: &Game, seats: usize, count: usize) -> Tally {")
code += [f"    if which == {i} {{ return of_{i}(plays, game, seats, count); }}" for i in range(len(terms))] + ["    none()\n}"]
text = (here / "play.rt").read_text().replace("USES", "\n".join(f"use {p}::{{{', '.join(o)}}};" if len(o) > 1 else f"use {p}::{o[0]};" for p, o in sorted(uses.items()))).replace("PARTS", "\n".join(code))
(here / "src").mkdir(exist_ok=True); (here / "src/main.rt").write_text(text)
(here / "parts.txt").write_text("".join(f"{i}\t{n}\t{t}\n" for i, ((n, _), t) in enumerate(zip(rows, terms)))); (here / "packages.txt").write_text("\n".join(sorted(uses)) + "\n")
