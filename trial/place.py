"""place.py BASE PACKAGE low|high [first|feed]: the selection in BASE with the package's part in the place its type names."""
import re, subprocess, sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
def read(text):
    # each list as (start, end, items), each word as (start, end, word)
    stack, top = [], []
    for m in re.finditer(r'\(|\)|[^\s()]+', text):
        if m[0] == "(": stack.append((m.start(), top)); top = []
        elif m[0] == ")":
            start, outer = stack.pop(); outer.append((start, m.end(), top)); top = outer
        else: top.append((m.start(), m.end(), m[0]))
    return top
def lists(items):
    for x in items:
        if isinstance(x[2], list): yield x; yield from lists(x[2])
def plain(x): return x[2] if not isinstance(x[2], list) else "(" + " ".join(plain(y) for y in x[2]) + ")"
# the engine's arguments by position, after its name
PLACES = {"(scoring.Score scoring.Asked)": ("order", "ranking.ranking", {"ranking.ranking": 2}),
          "(scoring.Score scoring.Stored)": ("worth", "ranking.ranking", {"ranking.ranking": 3}),
          "drafting.Guesser": ("guesser", None, {"cut_guessing.cut_guessing": 5, "running_ahead.running_ahead": 6}),
          "drafting.Count": ("count", None, {"cut_guessing.cut_guessing": 6, "running_ahead.running_ahead": 7}),
          "gathering.Gathering": ("gather", None, {"running_ahead.running_ahead": 5}),
          "first": ("first", None, {"cut_guessing.cut_guessing": 3, "running_ahead.running_ahead": 3}),
          "feed": ("feed", None, {"cut_guessing.cut_guessing": 4, "running_ahead.running_ahead": 4})}
def part(name, which):
    """The package's term with its smallest or largest known values, and its type."""
    text = (root / f"library/engine/{name}/package.evolve").read_text(); facts = list(lists(read(text)))
    mean = next(x[2] for x in facts if x[2] and x[2][0][2] == "mean" and x[2][1][2] == name)
    kind, count = mean[3], 0
    while isinstance(kind[2], list) and kind[2][0][2] == "fn":
        if plain(kind[2][1]) != "Nat": sys.exit(f"{name} takes {plain(kind[2][1])}, not only numbers: give the term by hand")
        kind, count = kind[2][2], count + 1
    if not count: return f"{name}.{name}", plain(kind)
    said = [plain(x) for x in facts if x[2] and x[2][0][2] == "know"]; pick = min if which == "low" else max
    whole = [tuple(map(int, m.split())) for s in said for m in re.findall(rf"\({name}((?: \d+){{{count}}})\)", s)]
    if whole: values = pick(whole)
    else:
        opened = next(x[2] for x in facts if x[2] and x[2][0][2] == "impl" and plain(x[2][4]).startswith(f"({name} "))
        names = [y[2][0][2] for y in opened[2][2]]; needs = {plain(y).strip("()").split()[1]: plain(y).strip("()").split()[0] for y in opened[3][2]}
        values = [pick(int(v) for s in said for v in re.findall(rf"\({needs[n]} (\d+)\)", s)) for n in names]
    return f"({name}.{name} {' '.join(map(str, values))})", plain(kind)
if __name__ == "__main__":
    base, name, which, *say = sys.argv[1:]; text = Path(base).read_text()
    if name == "today": print(text, end=""); sys.exit()
    term, kind = part(name, which)
    if kind == "(scoring.Score feeding.Portion)":
        if not say: sys.exit(f"{name} is a rule for pieces: say first or feed")
        kind = say[0]
    if kind not in PLACES: sys.exit(f"{name} is a {kind}, which has no place here")
    place, _, at = PLACES[kind]
    for x in lists(read(text)):
        if x[2] and x[2][0][2] in at:
            spot = x[2][at[x[2][0][2]]]
            # an order goes inside the rule that puts replies that have begun first
            if place == "order" and isinstance(spot[2], list) and spot[2][0][2] == "begun_first.begun_first" and name != "begun_first": spot = spot[2][-1]
            # a guesser goes inside the rule that says who may guess
            if place == "guesser" and isinstance(spot[2], list) and spot[2][0][2] == "second_chance.second_chance": spot = spot[2][-1]
            start, end, _ = spot; print(text[:start] + term + text[end:], end=""); print(f"{place}: {text[start:end]} becomes {term}", file=sys.stderr); break
    else: sys.exit(f"this engine has no place for {place}")
