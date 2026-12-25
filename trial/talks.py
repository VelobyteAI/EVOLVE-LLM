import collections, concurrent.futures, json, random, signal, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

root, work = Path(__file__).resolve().parent.parent, Path(tempfile.mkdtemp())
WORDS = "river stone garden window market harbour letter winter engine paper bridge forest candle mirror island valley copper silver ladder basket".split()
TALKS, TURNS = 20, 6
bad, port = 0, 18500


def words(dice, count):
    return " ".join(dice.choice(WORDS) for _ in range(count))


def config(name, places, factors, most):
    global port
    port += 1
    run = json.loads((root / "configs/qwen3-cpu.json").read_text())
    run.update(port=port, capacity=places, context=6144, max_tokens=most, default_tokens=most)
    library = run["callable"]["library"]
    run["callable"] = [{"library": library, "config": {
        "command": ["python3", "{root}/callables/process/serve.py", "{root}/trial/model.py"], "model": "{assets}", "budget": 512,
        "log": str(work / f"{name}.{card}.log"), "dead": str(work / f"{name}.{card}.dead"), "factor": factor}} for card, factor in enumerate(factors)]
    path = root / f"configs/trial-{name}.json"
    path.write_text(json.dumps(run))
    return path, run


def talk(run, number, system, starts, dies):
    dice = random.Random(number)
    messages = [{"role": "system", "content": system}] if system else []
    time.sleep(starts)
    told = []
    for turn in range(TURNS):
        size = dice.randint(200, 800) if turn == 0 else dice.randint(20, 100)
        messages.append({"role": "user", "content": f"{words(dice, size)} #{number:02}{turn:02}"})
        body = json.dumps({"model": "Qwen/Qwen3-0.6B", "messages": messages, "max_tokens": run["max_tokens"], "temperature": 0}).encode()
        began = time.monotonic()
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{run['port']}/v1/chat/completions", body, {"Content-Type": "application/json"}), timeout=120) as reply:
            said = json.loads(reply.read())
        text = said["choices"][0]["message"]["content"]
        told.append((f"{number:02}{turn:02}", began, time.monotonic(), said["usage"]["prompt_tokens"], text, said["choices"][0]["finish_reason"]))
        messages.append({"role": "assistant", "content": text})
        time.sleep(dice.random() * 0.4)
    return told


def landed(name):
    where, fed = {}, []
    for card in 0, 1:
        path, rows = work / f"{name}.{card}.log", []
        for line in path.read_text().splitlines() if path.exists() else ():
            rows += json.loads(line)[1]
        fed.append(sum(count for _, _, count, *_ in rows if count > 17))
        last = collections.defaultdict(list)
        for sequence, base, count, want, tag in rows:
            chain = last[sequence]
            if not chain or chain[-1][0] + chain[-1][1] != base or chain[-1][2]:
                chain.clear()
            chain.append((base, count, want))
            if tag:
                where.setdefault(tag, []).append((card, sum(c for _, c, _ in chain)))
    return where, fed


def played(rule, image_of, name, places=24, factors=(1, 1), most=200, system="", gap=0.0, dies=None):
    global bad
    name = f"{name}-{rule}"
    path, run = config(name, places, factors, most)
    image = work / name
    subprocess.run([root / "prepare", image_of, path, image], check=True, stdout=subprocess.DEVNULL)
    errors = (work / f"{name}.err").open("w")
    server = subprocess.Popen([root / "serve", image, path], stdout=subprocess.PIPE, stderr=errors, text=True)
    if not any(line.startswith("ready") for line in server.stdout):
        sys.exit(f"{name} did not start: " + (work / f"{name}.err").read_text()[-1500:])
    with concurrent.futures.ThreadPoolExecutor(TALKS + 1) as pool:
        if dies is not None:
            pool.submit(lambda: (time.sleep(dies), (work / f"{name}.1.dead").touch()))
        talks = [pool.submit(talk, run, number, system, number * gap, dies) for number in range(TALKS)]
        turns = {}
        for one in talks:
            try:
                turns.update((t[0], t) for t in one.result())
            except Exception as wrong:
                bad += 1
                print("WORDS FAIL", name, repr(wrong)[:200], flush=True)
    server.send_signal(signal.SIGINT)
    code = server.wait(60)
    if code:
        bad += 1
        print("WORDS FAIL", name, "ends with", code, (work / f"{name}.err").read_text()[-400:].replace("\n", " "), flush=True)
    where, fed = landed(name)
    errors = [line for line in (work / f"{name}.err").read_text().splitlines() if line.strip()]
    for line in errors[:12]:
        print("WORDS SAID", name, line[:400], flush=True)
    for card in 0, 1:
        calls = [json.loads(line) for line in (work / f"{name}.{card}.log").read_text().splitlines()]
        print("WORDS PROCESSES", name, card, sum(len(call) == 3 for call in calls), flush=True)
        calls = [call for call in calls if len(call) == 2]
        starts = [at for at, (_, rows) in enumerate(calls) if any(base == 0 and count > 17 for _, base, count, *_ in rows)]
        late = [at for at in starts if at > len(calls) / 3]
        gap = max((b[0] - a[0], at) for at, (a, b) in enumerate(zip(calls, calls[1:])))
        print("WORDS CARD", name, card, f"{len(calls)} calls; texts read from nothing in calls {starts[:40]}; longest gap {gap[0]:.2f} s after call {gap[1]}", flush=True)
    home = later = forgot = again = 0
    cards = collections.Counter()
    for tag, (_, began, over, size, *_rest) in turns.items():
        seen = where.get(tag, [])
        if not seen:
            continue
        cards[seen[-1][0]] += 1
        again += len(seen) > 1
        before = where.get(f"{tag[:2]}{int(tag[2:]) - 1:02}")
        if before:
            later += 1
            at_home = seen[0][0] == before[-1][0]
            home += at_home
            forgot += at_home and seen[0][1] > size / 2
    events = sorted(e for tag, (_, began, over, *_rest) in turns.items() if tag in where for e in ((began, 1, where[tag][-1][0]), (over, -1, where[tag][-1][0])))
    busy, peak, apart, spill, later_apart = [0, 0], [0, 0], 0, None, 0
    for _, step, card in events:
        if spill is None and step == 1 and card != events[0][2]:
            spill = busy[events[0][2]]
        busy[card] += step
        if spill is not None:
            later_apart = max(later_apart, abs(busy[0] - busy[1]))
        peak[card] = max(peak[card], busy[card])
        apart = max(apart, abs(busy[0] - busy[1]))
    first = [where[f"{n:02}00"][0][0] for n in range(TALKS) if f"{n:02}00" in where]
    lasted = sorted(over - began for _, began, over, *_rest in turns.values())
    print(f"WORDS {name}: {len(turns)} of {TALKS * TURNS} turns; later turns at home {home} of {later}, of those read anew {forgot}; tokens read {sum(fed)} ({fed[0]} + {fed[1]}); "
          f"turns a card {cards[0]} + {cards[1]}; first turns {''.join(map(str, first))}; most at once {peak[0]} + {peak[1]}, furthest apart {apart}, after the first spill {later_apart}; the first spill at {spill} open; smallest first prompt {min(t[3] for tag, t in turns.items() if tag.endswith("00"))}; started twice {again}; "
          f"a turn: middle {lasted[len(lasted) // 2]:.2f} s, slowest {lasted[-1]:.2f} s; in all {max(t[2] for t in turns.values()) - min(t[1] for t in turns.values()):.1f} s", flush=True)
    counts = {"home": home, "read": sum(fed), "turns apart": abs(cards[0] - cards[1]), "open apart": apart, "after the spill": later_apart, "spill": -1 if spill is None else spill,
              "in all": round(max(t[2] for t in turns.values()) - min(t[1] for t in turns.values()), 1), "slowest": round(lasted[-1], 2)}
    return {tag: (t[3], t[4], t[5]) for tag, t in turns.items()}, counts


rules = dict(one.split("=") for one in sys.argv[1:])
shared = "You are a careful helper. " + words(random.Random(99), 1500)
longer = "You are a careful helper. " + words(random.Random(98), 3500)
plays = {"shared-crowd": {"system": shared}}
first, seen, rounds = {}, collections.defaultdict(list), 8
for round_ in range(rounds):
    for name, settings in plays.items():
        for rule, image in list(rules.items())[:: 1 if round_ % 2 == 0 else -1]:
            replies, counts = played(f"{rule}-{round_}", image, name, **settings)
            seen[name, rule].append(counts)
            base = first.setdefault(len(settings.get("system", "")), replies)
            if replies != base:
                bad += 1
                print("WORDS FAIL", name, rule, "other replies:", sum(replies.get(t) != base.get(t) for t in {*replies, *base}), flush=True)
for (name, rule), all_of in seen.items():
    print("WORDS TABLE", name, rule, "; ".join(f"{what} {' '.join(str(one[what]) for one in all_of)}" for what in all_of[0]), flush=True)
print("WORDS every reply the same in every play" if not bad else f"WORDS {bad} things wrong", flush=True)
sys.exit(bad > 0)
