import sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "framework"))
from varying.forms import read_forms, write

ways = {"every": 99, "outer": 1, "none": 0}
steps = read_forms((root / "framework/first/answering-log").read_text())[0][1:]
said = []
for step in steps:
    if step[0] == "state" and step[1][0] == "playing.Clears":
        veils = step[1][1]
        said.append(("state", ("refusals_pass.Passes_refusals" if veils[0] == "sure_stops.sure_stops" else "gates_by.Leaves_refusals", veils)))
for way in ways:
    out = []
    for step in steps:
        if step[0] == "bind":
            out += said[-ways[way]:] if ways[way] else []
            join = step[2]
            gate = ("refusing.gated", ("refusing.seats", "dialect"), join[4], ("waiting_limit.waiting_limit", "16"))
            step = (*step[:2], (*join[:4], gate, *join[5:]))
        if step[0] == "pick":
            assert step[1][1].startswith("01"), step
            step = ("pick", ("yield", "0101" + step[1][1][2:]), *step[2:])
        out.append(step)
    (root / f"trial/log-{way}").write_text("(log\n" + "\n".join("  " + write(s) for s in out) + ")\n")
    print(way, len(out), "steps")
folder = root / "trial/gated"
folder.mkdir(exist_ok=True)
(folder / "log").write_text((root / "trial/log-every").read_text())
(folder / "problem").write_text("answering\n")
