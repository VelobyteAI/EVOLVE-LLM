"""against.py PLAYS BEFORE AFTER LOAD...: plays each load PLAYS times with both images, one after the other, and compares them in words.
BEFORE and AFTER are images, or IMAGE@NAME=VALUE to set something for the made-up model."""
import json, os, statistics, subprocess, sys, tempfile
from pathlib import Path
plays, before, after = int(sys.argv[1]), sys.argv[2], sys.argv[3]; here = Path(__file__).resolve().parent; secs = os.environ.get("SECS", "25")
def play(where, load):
    image, _, more = where.partition("@"); env = dict(x.split("=", 1) for x in more.split(",") if x)
    with tempfile.NamedTemporaryFile() as f:
        done = subprocess.run([sys.executable, here / "run.py", image, *load.split(), secs], env={**os.environ, **env, "VERDICT": f.name, "SHOW": "1"}, capture_output=True, text=True, timeout=600)
        print(where, done.stdout, done.stderr[-800:])
        return json.loads(Path(f.name).read_text()) if not done.returncode else None
def size(a, b, more, less):
    if a == b: return "the same"
    if not b: return "none at all"
    r = (b + 1e-9) / (a + 1e-9); d = max(r, 1 / r)
    if r < .5: return "less than " + ("a tenth" if r < .1 else "a quarter" if r < .25 else "half") + " of before"
    return "about the same" if d < 1.05 else ("somewhat " if d < 1.25 else "much ") + (more if r > 1 else less)
def calls(a, b): return "the same" if abs(a - b) <= 1 else ("longer" if b > a else "shorter") + (", but still short" if b <= 20 else "")
mid = lambda runs, f: statistics.median(f(r) for r in runs)
for load in sys.argv[4:]:
    pairs = [(play(before, load), play(after, load)) for _ in range(plays)]
    if any(a is None or b is None for a, b in pairs): print(f"WORDS {load}: a play broke off ({sum(a is None for a, _ in pairs)} before, {sum(b is None for _, b in pairs)} after)"); continue
    A, B = zip(*pairs); said = []
    said.append("a reply stood still " + ("in neither" if not any(r["over"] for r in A + B) else "only before" if not any(r["over"] for r in B) else "only after" if not any(r["over"] for r in A) else "in both, " + size(mid(A, lambda r: r["over"]), mid(B, lambda r: r["over"]), "more often after", "less often after")))
    said.append("the longest pause is " + calls(mid(A, lambda r: r["pause"]), mid(B, lambda r: r["pause"])))
    said.append("tokens in the time: " + size(mid(A, lambda r: r["tokens"]), mid(B, lambda r: r["tokens"]), "more", "less"))
    said.append("entries in a call: " + size(mid(A, lambda r: r["entries"]), mid(B, lambda r: r["entries"]), "more", "fewer"))
    said.append("calls a token: " + size(mid(A, lambda r: r["per100"]), mid(B, lambda r: r["per100"]), "more", "fewer"))
    said.append("guesses right a token: " + size(mid(A, lambda r: r["right"]), mid(B, lambda r: r["right"]), "more", "fewer"))
    for who in ("short", "long"):
        if all(r[who] for r in A + B): said.append(f"first token of {who} questions, median and longest: " + " and ".join("the same" if abs(mid(A, lambda r: r[who][i]) - mid(B, lambda r: r[who][i])) < .02 else size(mid(A, lambda r: r[who][i]), mid(B, lambda r: r[who][i]), "later", "sooner") for i in (0, 2)))
    if load.startswith("fails"): said.append("went on in another sequence after a failure: " + ("nobody after" if not any(r["away"] for r in B) else size(mid(A, lambda r: r["away"]), mid(B, lambda r: r["away"]), "more often", "less often")) + "; told that they failed: " + size(mid(A, lambda r: r["failed"]), mid(B, lambda r: r["failed"]), "more", "fewer"))
    elif any(r["failed"] for r in A + B): said.append("told that they failed: " + ("only before" if not any(r["failed"] for r in B) else "only after" if not any(r["failed"] for r in A) else "in both"))
    if any(r["ended"] is not None for r in A + B): said.append("THE WORKER ENDED BY ITSELF " + ("before" if any(r["ended"] is not None for r in A) else "after"))
    print(f"WORDS {load}: " + "; ".join(said))
