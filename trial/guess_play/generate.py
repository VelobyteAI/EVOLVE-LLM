"""generate.py: writes src/main.rt with a few settings of kept_corpus and today's guesser, and parts.txt with a line for each number that the program takes."""
from pathlib import Path
here = Path(__file__).resolve().parent
second = lambda g: f"second_chance_open(100, 16, 64, 2, {g})"
cut = lambda g: f"evenly_cut_open(112, 3, {g})"
earn = lambda g: f"earning_all_open(25, 1, 0, {g})"
forms = {"alone": lambda g: g, "second": lambda g: cut(second(g)), "earning": lambda g: earn(cut(second(g)))}
parts = [("self_suffix", f, "4 8 2 4096", w("self_suffix_open(4, 8, 2, 4096)")) for f, w in forms.items()]
for v in ((64, 2048, 6, 32, 4, 16), (64, 2048, 4, 12, 4, 16), (64, 2048, 6, 32, 4, 64), (64, 2048, 6, 32, 2, 64), (64, 2048, 5, 32, 2, 64), (64, 2048, 8, 32, 4, 64), (64, 2048, 10, 32, 4, 64)):
    parts += [("kept_corpus", f, " ".join(map(str, v)), w(f"kept_corpus_open({', '.join(map(str, v))})")) for f, w in forms.items()]
uses = ["earning", "evenly_cut", "kept_corpus", "second_chance", "self_suffix"]
openers = dict(zip(uses, ["earning_all_open", "evenly_cut_open", "kept_corpus_open", "second_chance_open", "self_suffix_open"]))
code = ["fn chosen(which: usize, plays: usize, talks: &[Talk], seats: usize, count: usize) -> Tally {", "    let mut tally = none();"]
code += [f"    if which == {i} {{ for _ in 0..plays {{ tally = play({p[3]}, talks, seats, count); }} }}" for i, p in enumerate(parts)] + ["    tally", "}"]
(here / "src/main.rt").write_text((here / "play.rt").read_text().replace("USES", "\n".join(f"use {p}::{o};" for p, o in openers.items())).replace("PARTS", "\n".join(code)))
(here / "parts.txt").write_text("".join(f"{i}\t{a}\t{b}\t{c}\t{d}\n" for i, (a, b, c, d) in enumerate(parts)))
(here / "packages.txt").write_text("\n".join(uses) + "\n")
