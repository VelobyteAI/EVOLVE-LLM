"""generate.py [PACKAGE...]: writes src/main.rt with every guesser of the library, and parts.txt with a line for each number that the program takes.
Parts and values are read from the packages: the smallest, the middle and the largest value that has a line."""
import re, sys
from pathlib import Path
here = Path(__file__).resolve().parent; library = here.parents[1] / "library/engine"; only = sys.argv[1:]
def read(text):
    stack, items = [], []
    for m in re.finditer(r"\(|\)|[^\s()]+", text):
        if m[0] == "(": stack.append(items); items = []
        elif m[0] == ")": outer = stack.pop(); outer.append(items); items = outer
        else: items.append(m[0])
    return items
def flat(t): return t if isinstance(t, str) else "(" + " ".join(map(flat, t)) + ")"
def facts(name): return read((library / name / "package.evolve").read_text())[0]
def values(name, pred):
    if "." in pred: name, pred = pred.split(".")
    return sorted({int(z[1]) for k in facts(name) if k[0] == "know" and k[2] == [] and k[3] == [] for z in k[4] if isinstance(z, list) and len(z) == 2 and z[0] == pred and z[1].isdigit()})
SOURCE = "self_suffix_open(4, 8, 2, 4096)"; TRIED = f"second_chance_open(100, 16, 64, 2, {SOURCE})"
today = lambda inner: f"evenly_cut_open(112, 3, second_chance_open(100, 16, 64, 2, {inner}))"
uses = {"self_suffix": {"self_suffix_open"}, "second_chance": {"second_chance_open"}, "evenly_cut": {"evenly_cut_open"}, "sure_match": {"sure_match_open"}}
parts = [("today", "in place", "today's", today(SOURCE))]
for path in sorted(library.glob("*/package.evolve")):
    name = path.parent.name
    if only and name not in only: continue
    pack = facts(name)
    for f in pack:
        if f[0] != "impl" or flat(f[5]) != "drafting.Guesser": continue
        opener, takes, needs = f[1], f[2], {n[1]: n[0] for n in f[3] if isinstance(n, list) and len(n) == 2}
        rows = sorted({tuple(map(int, r.split())) for k in pack if k[0] == "know" for r in re.findall(rf"\({flat(f[4][0])}((?: \d+)+)\)", flat(k[4]))})
        inner = [a for a, t in takes if t == "drafting.Guesser"]; numbers = [a for a, t in takes if t == "Nat"]
        assert len(inner) + len(numbers) == len(takes), name
        seen = set(); uses.setdefault(name, set()).add(opener)
        for word, pick in (("low", lambda v: v[0]), ("middle", lambda v: v[len(v) // 2]), ("high", lambda v: v[-1])):
            value = dict(zip(numbers, pick(rows))) if rows and not inner else {a: pick(values(name, needs[a])) for a in numbers}
            row = " ".join(str(value[a]) for a in numbers)
            if row in seen: continue
            seen.add(row)
            for form in ("alone", "in place"):
                if inner:
                    fill = {a: [SOURCE if form == "alone" else TRIED, "sure_match_open(5, 4096)"][i] for i, a in enumerate(inner)}
                    term = f"{opener}({', '.join(fill.get(a) or str(value[a]) for a, _ in takes)})"
                else:
                    term = f"{opener}({', '.join(str(value[a]) for a in numbers)})"
                    if form == "in place": term = today(term)
                parts.append((opener[:-5], form, row, term))
known = {p[3] for p in parts}
def more(name, form, row, term):
    if term not in known: known.add(term); parts.append((name, form, row, term))
if not only:
    import itertools
    grids = {"self_suffix": [[3, 4, 5], [8, 16, 32], [1, 2, 4], [4096]], "conf_lz_guesser": [[3, 4], [5, 6, 8], [1, 2, 4], [128, 256, 512], [1, 2], [4096]]}
    for name, grid in grids.items():
        for v in itertools.product(*grid): more(name, "in place", " ".join(map(str, v)), today(f"{name}_open({', '.join(map(str, v))})"))
    for label, inner in (("self_suffix 4 8 2", SOURCE), ("self_suffix 5 32 4", "self_suffix_open(5, 32, 4, 4096)"), ("conf_lz 4 8 4 512 2", "conf_lz_guesser_open(4, 8, 4, 512, 2, 4096)")):
        for e, v in (("earning_all", "25, 1, 0"), ("earning", "100, 64, 40"), ("earning_all", "50, 16, 40")):
            more(e, "within", f"{v.replace(',', '')} | {label}", f"evenly_cut_open(112, 3, {e}_open({v}, second_chance_open(100, 16, 64, 2, {inner})))")
    # every rule that goes round a guesser, inside evenly_cut: round today's self_suffix, and round second_chance too
    for name, form, row, term in list(parts):
        if form in ("alone", "in place") and SOURCE in term and not term.startswith("evenly_cut_open") and not term.startswith("self_suffix_open"):
            more(name, "within" if form == "alone" else "within+", row, f"evenly_cut_open(112, 3, {term})")
    for name, head, docs, windows, last in (("adaptive_order_corpus", "3, 5, 4, 12, 8, 60, 16", [32, 64], [2048, 4096, 8192], "1, 256, 2"), ("fallback_order_corpus", "3, 5, 4, 12, 32, 40, 32", [32, 64], [2048, 4096, 8192], "1, 256, 2"), ("tight_cont_corpus", "3, 5, 4, 16, 32, 40, 32", [64, 128, 256], [2048, 4096, 8192], "1")):
        for cont in values(name, "MinCont")[-2:]:
            for d in docs:
                for w in windows: more(name, "in place", f"{head}, {cont}, {last}, {d}, {w}".replace(",", ""), today(f"{name}_open({head}, {cont}, {last}, {d}, {w})"))
    for label, inner in (("self_suffix 4 32 4", "self_suffix_open(4, 32, 4, 4096)"), ("self_suffix 5 32 4", "self_suffix_open(5, 32, 4, 4096)"), ("conf_lz 4 8 4 128 2", "conf_lz_guesser_open(4, 8, 4, 128, 2, 4096)"), ("lz_suffix 3 32 8", "lz_suffix_open(3, 32, 8, 4096)"), ("adaptive_order", "adaptive_order_corpus_open(3, 5, 4, 12, 8, 60, 16, 256, 1, 256, 2, 64, 8192)")):
        second = f"second_chance_open(100, 16, 64, 2, {inner})"
        for rule, term in (("earning_all 25 1 0", f"earning_all_open(25, 1, 0, {second})"), ("earning 100 64 40", f"earning_open(100, 64, 40, {second})"), ("second_chance 150 16 64 2", f"second_chance_open(150, 16, 64, 2, {inner})"), ("worthwhile 150 16 64", f"worthwhile_open(150, 16, 64, {inner})"), ("worthwhile 150 round second_chance", f"worthwhile_open(150, 16, 64, {second})")):
            more(rule.split()[0], "pair", f"{rule} | {label}", f"evenly_cut_open(112, 3, {term})")
if "kept_corpus" in only:
    import itertools
    for v in itertools.product([64, 128], [1024, 2048, 4096], [3, 4, 5], [12, 32], [2, 4, 8], [4, 16, 64]):
        term, row = f"kept_corpus_open({', '.join(map(str, v))})", " ".join(map(str, v))
        more("kept_corpus", "in place", row, today(term))
        if v == (64, 2048, 4, 12, 4, 16): more("kept_corpus", "alone", row, term)
    for name, head, tail in (("adaptive_order_corpus", "3, 5, 4, 12, 8, 60, 16", "256, 1, 256, 2"), ("fallback_order_corpus", "3, 5, 4, 12, 32, 40, 32", "128, 1, 256, 2")):
        for d in (32, 64): more(name, "in place", f"{head}, {tail}, {d}, 8192".replace(",", ""), today(f"{name}_open({head}, {tail}, {d}, 8192)"))
groups = {}
for i, p in enumerate(parts): groups.setdefault(p[0], []).append((i, p[3]))
code = []
for g, arms in groups.items():
    code.append(f"fn of_{g}(which: usize, plays: usize, talks: &[Talk], seats: usize, count: usize) -> Tally {{\n    let mut tally = none();")
    code += [f"    if which == {i} {{ for _ in 0..plays {{ tally = play({term}, talks, seats, count); }} }}" for i, term in arms]
    code.append("    tally\n}\n")
code.append("fn chosen(which: usize, plays: usize, talks: &[Talk], seats: usize, count: usize) -> Tally {")
for g, arms in groups.items():
    # the numbers of a part stand together, but some come later
    runs = []
    for i, _ in arms:
        if runs and runs[-1][1] == i - 1: runs[-1][1] = i
        else: runs.append([i, i])
    code += [f"    if which >= {a} && which <= {b} {{ return of_{g}(which, plays, talks, seats, count); }}" for a, b in runs]
code.append("    none()\n}")
text = (here / "play.rt").read_text().replace("USES", "\n".join(f"use {p}::{{{', '.join(sorted(o))}}};" if len(o) > 1 else f"use {p}::{min(o)};" for p, o in sorted(uses.items()))).replace("PARTS", "\n".join(code))
(here / "src/main.rt").write_text(text)
(here / "parts.txt").write_text("".join(f"{i}\t{a}\t{b}\t{c}\t{d}\n" for i, (a, b, c, d) in enumerate(parts)))
(here / "packages.txt").write_text("\n".join(sorted(uses)) + "\n")
