import sys, collections
name, timed, marks = sys.argv[1:4]
m = {}
for l in open(marks):
    k, v = l.split(); m[k] = float(v)
rows = [l.split() for l in open(timed)] if timed else []
rows = [(float(r[0]), float(r[1]), float(r[2]) + float(r[3]), int(r[4]), r[5], r[6]) for r in rows]
def union(rs):
    t = 0; end = 0
    for a, b in sorted((r[0], r[1]) for r in rs):
        a = max(a, end)
        if b > a: t += b - a; end = b
    return t
wall = m["end"] - m["begin"]
print(f"WORDS {name}: whole {wall:.1f} s = lint {m['linted'] - m['begin']:.1f} + realize {m['realized'] - m['linted']:.1f} + prove {m['end'] - m['realized']:.1f}; largest process {max([r[3] for r in rows] or [0]) / 1048576:.2f} GB; processor {sum(r[2] for r in rows):.0f} s")
for part, a, b in (("realize", m["linted"], m["realized"]), ("prove", m["realized"], m["end"])):
    here = [r for r in rows if a <= r[0] < b]; g = collections.defaultdict(list)
    for r in here: g[r[4]].append(r)
    print(f"WORDS   {part}: " + "; ".join(f"{k} {union(v):.1f} s in {len(v)}" for k, v in sorted(g.items(), key=lambda z: -union(z[1]))[:9]) + f"; the shell between {b - a - union(here):.1f} s")
    c = collections.defaultdict(float)
    for r in here:
        if r[4].startswith("rattle:"): c[r[4][7:] + " " + r[5]] += r[1] - r[0]
    print(f"WORDS     longest: " + ", ".join(f"{k} {v:.1f}" for k, v in sorted(c.items(), key=lambda z: -z[1])[:10]))
