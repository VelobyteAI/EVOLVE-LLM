"""Plays a load against a built worker with the made-up model behind it, and counts what the check asks for."""
import http.client
import json
import os
import random
import shutil
import signal
import socket
import subprocess
import tempfile
import threading
import time
from bisect import bisect
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIMITS = {"context": 2048, "max_tokens": 1024, "default_tokens": 256}


def words(draw, count):
    return "".join(f" w{draw.randrange(9999)}" for _ in range(count))


def prompt(load, client, draw):
    """How many words a question has, and how long its reply may be."""
    if load == "beside":
        return (draw.randrange(265, 330) if client % 3 == 0 else draw.choice([8, 12, 20])), 340
    if load == "even":
        return draw.choice([8, 12, 20]), 900
    long = load == "edits" or (load == "mix" and draw.random() < .3)
    return (120 if long else draw.choice([8, 12, 20, 40])), 900


class Game:
    def __init__(self, port, load, seconds):
        self.port, self.load, self.end = port, load, time.time() + seconds
        self.came, self.told, self.done, self.broken = defaultdict(list), {}, {}, []

    def ask(self, name, messages, most):
        self.came[name].append(time.time())
        question = name, len(self.came[name])
        pieces = self.told[question] = []
        line = http.client.HTTPConnection("127.0.0.1", self.port, timeout=120)
        line.request("POST", "/v1/chat/completions", json.dumps({"messages": messages, "max_tokens": most, "stream": True}))
        text = ""
        for event in line.getresponse():
            if event.startswith(b"data: {"):
                said = json.loads(event[6:])
                if "choices" not in said:
                    self.broken.append(question)
                    break
                piece = said["choices"][0]["delta"].get("content")
                if piece:
                    text += piece
                    pieces.append(time.time())
        self.done[question] = time.time()
        return text

    def chat(self, name, draw):
        messages = []
        for turn in range(4):
            messages.append({"role": "user", "content": ("" if turn else name) + words(draw, 6)})
            messages.append({"role": "assistant", "content": self.ask(name, messages, 340)})

    def client(self, number):
        draw, count = random.Random(number), 0
        time.sleep(0.01 * number)
        while time.time() < self.end:
            count += 1
            name = f"{number} {count}"
            if self.load == "chats" and number < 40:
                self.chat(name, draw)
                continue
            if self.load == "same":
                # three clients ask the same question, one shortly after the other
                name, shared = f"{number // 3} {count}", random.Random(number // 3 * 1000 + count)
                time.sleep(0.02 * (number % 3))
                size, most = shared.choice([8, 12, 20]), 340
                text = words(shared, size)
            else:
                size, most = prompt(self.load, number, draw)
                text = words(draw, size)
            self.ask(name, [{"role": "user", "content": name + text}], most)

    def quietly(self, number):
        try:
            self.client(number)
        except (OSError, http.client.HTTPException):
            self.broken.append(number)

    def run(self, clients):
        threads = [threading.Thread(target=self.quietly, args=(number,)) for number in range(clients)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()


def prepared(image, work, load, sequences, config):
    """A copy of the image with the made-up model behind it."""
    shutil.copytree(image, work / "image")
    # serve.py must not divide a call, because the calls are what is counted
    model = {"command": ["python3", str(ROOT / "callables/process/serve.py"), str(HERE / "model.py")], "log": str(work / "calls"), "load": load, "draw": 0, "budget": 1 << 20}
    run = {**config, **LIMITS, "capacity": sequences, "callable": {"library": str(ROOT / "build/callables/process.so"), "config": model}}
    if load == "chats":
        # a next turn holds the whole last reply only if the prompt doesn't end with a think block
        profile = json.loads((ROOT / "models" / f"{config['model']}.json").read_text())
        profile["template"]["close"] = profile["template"]["close"][:3]
        run["model"] = work.name
        (ROOT / "models" / f"{work.name}.json").write_text(json.dumps(profile))
    (work / "config.json").write_text(json.dumps(run))
    (work / "facts").mkdir()
    try:
        subprocess.run([os.environ["ASSET_PYTHON"], "-I", "-S", ROOT / "framework/tools/profile.py", work / "config.json", work / "facts"], check=True)
    finally:
        (ROOT / "models" / f"{work.name}.json").unlink(missing_ok=True)
    shutil.copytree(work / "facts", work / "image", dirs_exist_ok=True)
    with socket.create_server(("127.0.0.1", 0)) as free:
        run["port"] = free.getsockname()[1]
    (work / "config.json").write_text(json.dumps(run))
    return run["port"]


def play(image, load, clients, sequences, seconds, config):
    with tempfile.TemporaryDirectory(prefix="check-") as place:
        work = Path(place)
        port = prepared(image, work, load, sequences, config)
        # when the worker stops, serve.py complains of the closed line, so what they say is only shown if the worker doesn't start
        with open(work / "said", "w") as said:
            server = subprocess.Popen([ROOT / "serve", work / "image", work / "config.json"], stdout=subprocess.PIPE, stderr=said, text=True)
        try:
            if "ready" not in server.stdout.readline():
                raise RuntimeError("the worker did not start: " + (work / "said").read_text()[-600:])
            game = Game(port, load, seconds)
            game.run(clients)
            ended = server.poll()
        finally:
            server.send_signal(signal.SIGINT)
            server.wait(60)
        return counted(game, [json.loads(line) for line in open(work / "calls")], ended)


def counted(game, calls, ended):
    times = [at for at, _ in calls]
    seen = defaultdict(list)
    for number, (at, entries) in enumerate(calls):
        for entry in entries:
            name = entry["question"]
            if name in game.came:
                turn = max(1, bisect(game.came[name], at))
                # a reply's last entry can still be read after the next turn was asked
                late = turn > 1 and entry["turn"] == turn - 1 and entry["fed"] <= 5
                seen[name, turn - late].append((number, entry))
    pauses = [bisect(times, b) - bisect(times, a) for told in game.told.values() for a, b in zip(told, told[1:])]
    played = [entry for at, entries in calls if at < game.end for entry in entries]
    lost = sum(max(0, a["sure"] - b["keep"]) for entries in seen.values() for (_, a), (n, b) in zip(entries, entries[1:]) if times[n] < game.end and a["sure"] - b["keep"] > 8)
    whole = [entries for question, entries in seen.items() if game.done.get(question, game.end) < game.end]
    return {"ended": ended, "broken": len(game.broken), "pause": max(pauses, default=0),
            # equal texts can't be told apart in the calls
            "again": 0 if game.load == "same" else 100 * lost / max(1, sum(e["fed"] for e in played)),
            "calls": sum(entries[-1][0] - entries[0][0] + 1 for entries in whole) / max(1, sum(entries[-1][1]["reply"] for entries in whole)),
            "sent": sum(e["guessed"] > 0 for e in played), "through": sum(e["right"] for e in played),
            "share": sum(e["right"] for e in played) / max(1, sum(entries[-1][1]["reply"] for entries in seen.values()))}
