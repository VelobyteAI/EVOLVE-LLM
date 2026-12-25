"""read.py same A.json B.json WHAT | read.py speed NAME=OUT.json ..."""
import json, statistics, sys
load = lambda path: json.load(open(path))
if sys.argv[1] == "same":
    a, b = ({(r["person"], r["turn"]): r["said"] for r in load(p)["rows"]} for p in sys.argv[2:4])
    apart = {}
    for person, turn in sorted(k for k in a if k[1]):
        if a[person, turn] != b.get((person, turn)): apart.setdefault(person, turn)
    people = len({p for p, _ in a})
    print(f"  {sys.argv[4]}: {people - len(apart)} of {people} talks are the same to their end" + (f"; the others part in turn {', '.join(str(t) for _, t in sorted(apart.items()))}" if apart else ""))
    for person, turn in list(sorted(apart.items()))[:3]: print(f"    person {person}, turn {turn}: {a[person, turn][:70]!r} against {(b.get((person, turn)) or '')[:70]!r}")
    once = sum(a[k] != b.get(k) for k in a if not k[1])
    print(f"    of the questions that come once, {once} of {sum(not k[1] for k in a)} replies differ")
    print("APART", len(apart) + once, file=sys.stderr)
else:
    for name, path in (x.split("=", 1) for x in sys.argv[2:]):
        got = load(path); turns = sorted({r["turn"] for r in got["rows"]}); said = []
        for t in turns:
            first = sorted(1000 * (r["first"] or r["took"]) for r in got["rows"] if r["turn"] == t)
            said.append(f"{'back alone, nobody beside' if t == 100 else f'turn {t}' if t else 'questions that come once'}: {statistics.median(first):.0f} ({first[0]:.0f} to {first[-1]:.0f})")
        long = [r["first"] or r["took"] for r in got["rows"] if 1 < r["turn"] < 100 and (r["prompt"] or 0) >= 2500]
        gaps = ", ".join(f"{1000 * w['gap']:.0f}" for w in sorted(got["writers"], key=lambda w: w["turn"]))
        once = [r["took"] for r in got["rows"] if not r["turn"]]
        if once: said.append(f"those to their end: {1000 * statistics.median(once):.0f}")
        print(f"  {name}: first token in ms, {'; '.join(said)}" + (f"; later turns of 2,500 tokens and more: {1000 * statistics.median(long):.0f}" if long else "") + f"; the writer's longest gap by turn {gaps} ms")
