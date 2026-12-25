import json, shutil, time, os, signal, subprocess, sys
from pathlib import Path
root, worker, out = Path(__file__).resolve().parent.parent, Path(sys.argv[1]).resolve(), Path(sys.argv[2])
out.mkdir()
conf = json.loads((root / "configs/qwen3-gpu-vllm-small.json").read_text())
today = json.loads((worker / "opened/today.json").read_text())
files = {}
for at, (name, places, piece) in enumerate([("store", 32, 256), ("plain", 0, 256), ("store-2048", 32, 2048), ("plain-again", 0, 256), ("store-again", 32, 256)]):
    place = out / name
    shutil.copytree(worker, place); (place / "offline.verdict").chmod(0o755); (place / "whole.json").unlink(missing_ok=True); (place / "callable.conf").unlink(missing_ok=True)
    own = {"command": ["python3", str(root / "callables/process/serve.py"), str(root / "trial/priced_model.py")], "budget": 8192, "draw": 0, "places": places, "loads": str(place / "loads")}
    (place / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps(own), "trusted"]))
    (place / "conf.json").write_text(json.dumps({**conf, "port": 18600 + at, "capacity": 8, "context": 4096, "numbers": {**today, "fixed_chunk.tokens": piece}}))
    server = subprocess.Popen([root / "serve", place, place / "conf.json"], stdout=subprocess.PIPE, stderr=open(out / f"{name}.err", "w"), text=True)
    if not any(line.startswith("ready") for line in iter(server.stdout.readline, "")): sys.exit(name + " did not start: " + (out / f"{name}.err").read_text())
    begun = time.monotonic()
    subprocess.run([sys.executable, root / "trial/play.py", str(18600 + at), "Qwen/Qwen3-0.6B", out / f"{name}.json", "16", "2", "4", "80"], env={**os.environ, "LONE": "8"}, check=True, timeout=400)
    server.send_signal(signal.SIGINT); server.wait(30)
    print("WORDS", name, f"{time.monotonic() - begun:.0f} s", (out / f"{name}.err").read_text().split("\n")[-2], flush=True)
    files[name] = out / f"{name}.json"
    alone = sorted((r["at"], r["took"], r["prompt"], r["first"]) for r in json.loads(files[name].read_text())["rows"] if r["turn"] == 100)
    moved = [tuple(map(float, line.split())) for line in (place / "loads").read_text().splitlines()]
    for at, took, prompt, first in alone:
        mine = [int(n) for when, n in moved if at <= when <= at + took]
        print(f"WORDS   alone: prompt {prompt}, first token {1000 * first:.0f} ms, {len(mine)} loads, the longest {max(mine, default=0)}, {sum(mine)} tokens copied")
said = subprocess.run([sys.executable, root / "trial/read.py", "speed", *(f"{k}={v}" for k, v in files.items())], text=True, capture_output=True, check=True).stdout
print("\n".join("WORDS" + line for line in said.splitlines()))
