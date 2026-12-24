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
# a part that wraps another one of its kind gets the one that stands in the engine
WRAPS = {"drafting.Guesser": "guesser", "(scoring.Score scoring.Asked)": "order", "(scoring.Score scoring.Stored)": "worth"}
def part(name, which):
    """The package's term with its smallest or largest known values, its type, and the kinds of part it wraps, in order."""
    text = (root / f"library/engine/{name}/package.evolve").read_text(); facts = list(lists(read(text))); pick = min if which == "low" else max
    said = [plain(x) for x in facts if x[2] and x[2][0][2] == "know"]
    opened = [x[2] for x in facts if x[2] and x[2][0][2] == "impl" and (plain(x[2][5]) in PLACES or plain(x[2][5]) == "(scoring.Score feeding.Portion)")]
    if not opened: sys.exit(f"{name} offers nothing that has a place here")
    _, _, takes, needs, term, kind = opened[0][:6]; bare = plain(term)
    if not isinstance(term[2], list): return f"{name}.{bare}", plain(kind), []
    called = term[2][0][2]; numbers = [y[2][0][2] for y in takes[2] if plain(y[2][1]) == "Nat"]; wraps = [(y[2][0][2], plain(y[2][1])) for y in takes[2] if plain(y[2][1]) != "Nat"]
    for _, k in wraps:
        if k not in WRAPS: sys.exit(f"{name} takes {k}, not only numbers: give the term by hand")
    # numbers known together, or each by itself
    whole = [tuple(map(int, m.split())) for s in said for m in re.findall(rf"\({called}((?: \d+){{{len(numbers)}}})[ )]", s)] if numbers else []
    if whole: known = dict(zip(numbers, pick(whole)))
    else:
        said_of = {v: k for k, v in (plain(y).strip("()").split()[:2] for y in needs[2] if len(plain(y).strip("()").split()) == 2)}
        known = {n: pick(int(v) for s in said for v in re.findall(rf"\({re.escape(said_of[n])} (\d+)\)", s)) for n in numbers}
    slots = {n: "{" + k + "}" for n, k in wraps}
    return "(" + " ".join([f"{name}.{called}"] + [str(known[y[2]]) if y[2] in known else slots.get(y[2], y[2]) for y in term[2][1:]]) + ")", plain(kind), [k for _, k in wraps]
if __name__ == "__main__":
    base, name, which, *say = sys.argv[1:]; text = Path(base).read_text()
    if name == "today": print(text, end=""); sys.exit()
    given = Path(__file__).resolve().parent / "terms" / name
    if given.exists():
        # a term written by hand, after the name of its place
        place, term = given.read_text().strip().split(" ", 1); kind, wraps = next(k for k, v in PLACES.items() if v[0] == place), []
    else: term, kind, wraps = part(name, which)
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
            inner = spot
            while wraps and isinstance(inner[2], list) and isinstance(inner[2][-1][2], list): inner = inner[2][-1]
            # a guesser goes inside the rule that says who may guess
            if place == "guesser" and not wraps and isinstance(spot[2], list) and spot[2][0][2] == "second_chance.second_chance": spot = spot[2][-1]
            for k in wraps: term = term.replace("{" + k + "}", text[inner[0]:inner[1]])
            start, end, _ = spot; print(text[:start] + term + text[end:], end=""); print(f"{place}: {text[start:end]} becomes {term}", file=sys.stderr); break
    else: sys.exit(f"this engine has no place for {place}")
