"""check.py IMAGE WHAT REFERENCE [IMAGE_FOR_ONE]: plays the fixed loads and says in words what a part does to them.
REFERENCE is a file with the counts of the engine without the part; if it isn't there, this engine becomes it.
Lines that begin with WORDS hold no numbers and may be public."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
image, what, reference = sys.argv[1:4]; alone = sys.argv[4] if len(sys.argv) > 4 else None; here = Path(__file__).resolve().parent
LOADS = [(image, "same", 63, "a question was asked three times"), (image, "beside", 64, "long prompts came in beside short questions"), (image, "mix", 64, "short and long questions came together"),
         (image, "edit", 64, "texts were being rewritten"), (image, "chats", 44, "chats went on"), (image, "even", 16, "there were as many clients as sequences")] + ([(alone, "even", 1, "one client was alone")] if alone else [])
STILL, AGAIN, MORE, SECONDS = 20, 5, 1.25, 10
before = json.loads(Path(reference).read_text()) if Path(reference).exists() else None; counts = {}; notes = []; broken = []
def play(where, load, clients):
    with tempfile.NamedTemporaryFile() as f:
        try: done = subprocess.run([sys.executable, here / "run.py", where, load, str(clients), str(SECONDS)], env={**os.environ, "VERDICT": f.name, "SHOW": "1"}, capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired: return ["the replies were not done after three minutes"]
        print(done.stdout, done.stderr[-600:])
        if done.returncode: broken.append("the play broke off"); return ["the play broke off"]
        v = json.loads(Path(f.name).read_text())
    said = []; key = f"{load} {clients}"; counts.setdefault(key, v)
    if v["ended"] is not None: said.append("the worker ended by itself")
    if v["pause"] > STILL: said.append("a reply stood still for a long time")
    if v["again"] > AGAIN: said.append("prompts were read again and again")
    if before and key in before and v["per100"] > MORE * before[key]["per100"]:
        # with fewer clients than sequences nothing excuses it; elsewhere it can be the price of something else, and is only noted
        if load == "even": said.append("replies took more calls than before")
        elif load != "same" and key not in notes: notes.append(key); print(f"WORDS NOTE {what}: replies took clearly more calls than before when {next(x[3] for x in LOADS if x[1] == load)}")
    if load == "even" and before and key in before:
        if v["right"] * MORE < before[key]["right"]: said.append("fewer guesses were right than before")
    return said
flagged = 0
for where, load, clients, words in LOADS:
    said = play(where, load, clients)
    if said:
        # one play can be chance: it counts if it comes again in one of two more
        if any([play(where, load, clients) for _ in range(2)]): flagged += 1; print(f"WORDS FLAG {what}: {' and '.join(said)} when {words}")
        else: print(f"WORDS once only {what}: {' and '.join(said)} when {words}")
if not before: Path(reference).write_text(json.dumps(counts))
if not before and any("the play broke off" in x for x in broken): print(f"WORDS NO REFERENCE: {what} could not be played, so nothing can be compared"); Path(reference).unlink(missing_ok=True); sys.exit(3)
print(f"WORDS VERDICT {what}: " + ("flagged" if flagged else "only noted" if notes else "nothing to remark"))
