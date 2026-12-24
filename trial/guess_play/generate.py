"""generate.py: writes src/main.rt, parts.txt and packages.txt for a few rules that could fall silent sooner, all inside evenly_cut 112 3."""
import re
from pathlib import Path
here = Path(__file__).resolve().parent
S = "self_suffix_open(4, 8, 2, 4096)"; C = "conf_lz_guesser_open(4, 8, 4, 128, 2, 4096)"
def second(gain, trial, often, tries, inner=S): return f"second_chance_open({gain}, {trial}, {often}, {tries}, {inner})"
T = second(100, 16, 64, 2)
rows = [
    [
        "today",
        "evenly_cut_open(112, 3, second_chance_open(100, 16, 64, 2, self_suffix_open(4, 8, 2, 4096)))"
    ],
    [
        "fallback_order_corpus | alone | 3 5 4 12 32 40 32 256 1 256 2 64 8192",
        "fallback_order_corpus_open(3, 5, 4, 12, 32, 40, 32, 256, 1, 256, 2, 64, 8192)"
    ],
    [
        "tight_cont_corpus | alone | 3 5 4 16 32 40 32 64 1 256 8192",
        "tight_cont_corpus_open(3, 5, 4, 16, 32, 40, 32, 64, 1, 256, 8192)"
    ],
    [
        "adaptive_order_corpus | in place | 3 5 4 12 8 60 16 256 1 256 2 64 8192",
        "evenly_cut_open(112, 3, second_chance_open(100, 16, 64, 2, adaptive_order_corpus_open(3, 5, 4, 12, 8, 60, 16, 256, 1, 256, 2, 64, 8192)))"
    ],
    [
        "self_suffix | in place | 5 32 4 4096",
        "evenly_cut_open(112, 3, second_chance_open(100, 16, 64, 2, self_suffix_open(5, 32, 4, 4096)))"
    ],
    [
        "cont_first_corpus | in place | 4 4 12 16 384 2 256 2 64 8192",
        "evenly_cut_open(112, 3, second_chance_open(100, 16, 64, 2, cont_first_corpus_open(4, 4, 12, 16, 384, 2, 256, 2, 64, 8192)))"
    ],
    [
        "conf_lz_guesser | in place | 4 8 4 512 2 4096",
        "evenly_cut_open(112, 3, second_chance_open(100, 16, 64, 2, conf_lz_guesser_open(4, 8, 4, 512, 2, 4096)))"
    ],
    [
        "deep_order_corpus | in place | 4 4 16 16 384 2 256 2 64 8192",
        "evenly_cut_open(112, 3, second_chance_open(100, 16, 64, 2, deep_order_corpus_open(4, 4, 16, 16, 384, 2, 256, 2, 64, 8192)))"
    ],
    [
        "earning_all | in place | 25 1 0",
        "earning_all_open(25, 1, 0, second_chance_open(100, 16, 64, 2, self_suffix_open(4, 8, 2, 4096)))"
    ],
    [
        "second_chance | alone | 150 16 64 2",
        "second_chance_open(150, 16, 64, 2, self_suffix_open(4, 8, 2, 4096))"
    ],
    [
        "earning | in place | 100 64 40",
        "earning_open(100, 64, 40, second_chance_open(100, 16, 64, 2, self_suffix_open(4, 8, 2, 4096)))"
    ]
]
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
