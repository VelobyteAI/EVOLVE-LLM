"""play.py PORT MODEL OUT PEOPLE TURNS AT_ONCE REPLY: talks that come back after their sequence went to others. Every person has one turn before anybody has the next.
Then as many questions that come once and never again (turn 0): with a full store each of them drives a text out.
LONE=8 in the environment: the first 8 people have long texts, and before those questions they come back once more, one after another with nobody beside them (turn 100), with a reply of 8 tokens."""
import http.client, json, os, random, sys, threading, time
port, model, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
people, turns, at_once, most = map(int, sys.argv[4:8])
WORDS = "river stone lamp winter bread paper field copper window letter garden engine salt bridge music shadow harbor clock forest road".split()
dice = random.Random(20261225)
longest = int(os.environ.get("LONGEST", 3300))
lone = min(people, int(os.environ.get("LONE", 0)))
ONCE = [f"Slip {n}. " + " ".join(dice.choice(WORDS) for _ in range(dice.randrange(300, max(301, longest * 5 // 11)))) + ". What are these words about? Two sentences." for n in range(people)]
MORE = ["Which word came first? Answer in one sentence.", "Make one sentence from five of the words.", "Which of the words would you strike out, and why? Two sentences.", "Say your last answer again in other words."]
texts = [f"Note {n}. " + " ".join(dice.choice(WORDS) for _ in range(dice.randrange(longest * 9 // 10 if n < lone else longest * 4 // 11, longest))) + ". What are these words about? Two sentences." for n in range(people)]


def ask(messages, most):
    begun = time.monotonic()
    while True:
        link = http.client.HTTPConnection("127.0.0.1", port, timeout=600)
        link.request("POST", "/v1/chat/completions", json.dumps({"model": model, "messages": messages, "max_tokens": most, "stream": True, "temperature": 0}), {"Content-Type": "application/json"})
        answer = link.getresponse()
        if answer.status != 503:
            break
        answer.read(); link.close(); time.sleep(0.02)
    if answer.status != 200:
        raise RuntimeError(f"{answer.status} {answer.read()[:200]}")
    said, first, last, gap, usage, done = "", None, None, 0.0, {}, False
    for line in answer:
        if line.strip() == b"data: [DONE]":
            done = True
            break
        if not line.startswith(b"data: {"):
            continue
        event = json.loads(line[6:])
        usage = event.get("usage") or usage
        part = "".join(c["delta"].get("content") or "" for c in event.get("choices", []))
        if part:
            now = time.monotonic()
            first, gap = (now - begun, gap) if last is None else (first, max(gap, now - last))
            last, said = now, said + part
    link.close()
    if not done:
        raise RuntimeError("the stream has no end")
    return {"said": said, "first": first, "gap": gap, "took": time.monotonic() - begun, "prompt": usage.get("prompt_tokens"), "given": usage.get("completion_tokens")}


talks, rows, lost, writers = [[] for _ in range(people)], [], [], []
ask([{"role": "user", "content": "Say one word."}], 4)
for turn in [*range(turns), -1]:
    if turn < 0:
        for n in range(lone if not lost else 0):
            talks[n].append({"role": "user", "content": MORE[n % len(MORE)]})
            rows.append({"person": n, "turn": 100, "at": time.time(), **ask(talks[n], 8)})
    waiting, lock = iter(range(people)), threading.Lock()

    def client():
        while True:
            with lock:
                n = next(waiting, None)
            if n is None:
                return
            talk = [] if turn < 0 else talks[n]
            talk.append({"role": "user", "content": ONCE[n] if turn < 0 else MORE[(n + turn) % len(MORE)] if turn else texts[n]})
            try:
                got = ask(talk, most)
            except Exception as error:
                lost.append(f"person {n}, turn {turn + 1}: {error!r}")
                return
            talk.append({"role": "assistant", "content": got["said"]})
            rows.append({"person": n, "turn": turn + 1, **got})

    def writer():
        try:
            writers.append({"turn": turn + 1, **ask([{"role": "user", "content": f"Story {turn}. Write a very long story in twenty numbered chapters about a ferry in winter."}], 700)})
        except Exception as error:
            lost.append(f"the writer in turn {turn + 1}: {error!r}")

    threads = [threading.Thread(target=client) for _ in range(at_once)] + [threading.Thread(target=writer)]
    for t in threads: t.start()
    for t in threads: t.join()
json.dump({"rows": sorted(rows, key=lambda r: (r["person"], r["turn"])), "writers": writers, "lost": lost}, open(out, "w"))
for one in lost[:5]: print("  LOST:", one)
sys.exit(bool(lost))
