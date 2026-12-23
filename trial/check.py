"""check.py IMAGE WHAT: plays the fixed loads and says in words whether a reply stood still or prompts were read again."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
image, what = sys.argv[1:3]; here = Path(__file__).resolve().parent
LOADS = [("same", 63, "a question was asked three times"), ("beside", 64, "long prompts came in beside short questions"), ("mix", 64, "short and long questions came together"),
         ("edit", 64, "texts were being rewritten"), ("chats", 44, "chats went on")]
STILL, AGAIN, SECONDS = 20, 5, 10
def play(load, clients):
    with tempfile.NamedTemporaryFile() as f:
        try: done = subprocess.run([sys.executable, here / "run.py", image, load, str(clients), str(SECONDS)], env={**os.environ, "VERDICT": f.name, "SHOW": "1"}, capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired: return ["the replies were not done after three minutes"], ""
        if done.returncode: return ["the play broke off"], done.stderr[-600:]
        v = json.loads(Path(f.name).read_text())
    said = []
    if v["ended"] is not None: said.append("the worker ended by itself")
    if v["pause"] > STILL: said.append(f"a reply stood still for {v['pause']} calls")
    if v["again"] > AGAIN: said.append(f"prompts were read again, {v['again']} of 100 tokens")
    return said, ""
flagged = 0
for load, clients, words in LOADS:
    said, why = play(load, clients)
    if said:
        # one play can be chance: it counts if it comes again in one of two more
        again = [play(load, clients)[0] for _ in range(2)]
        if any(again): flagged += 1; print(f"FLAG {what}: {' and '.join(said)} when {words}{why}", flush=True)
        else: print(f"once only {what}: {' and '.join(said)} when {words}", flush=True)
print(f"VERDICT {what}: " + (f"flagged on {flagged} of {len(LOADS)} loads" if flagged else "no reply stood still, and no prompt was read again"), flush=True)
