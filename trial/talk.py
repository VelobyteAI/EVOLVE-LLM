import json, sys, threading, time, urllib.request
port, limit = sys.argv[1], int(sys.argv[2])
topics = ["a lighthouse", "the number seven", "bread", "a river in winter", "chess", "rust on iron", "a letter", "the moon", "tin cans", "a bicycle", "rain", "an old map", "salt", "a clock", "paper boats", "ants"]
asked = [(f"Tell me about {t}. " + "Think of " * (3 * (i % 4)) + "it briefly.", 40 + 17 * (i % 7)) for i, t in enumerate(topics)]
def ask(question, most):
    body = json.dumps({"messages": [{"role": "user", "content": question}], "max_tokens": most}).encode()
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", body, {"Content-Type": "application/json"}), timeout=900) as r:
        said = json.load(r)
    return said["choices"][0]["message"].get("content"), said["usage"]["completion_tokens"]
alone = [ask(*a) for a in asked]
together, ends, turns = [None] * len(asked), [0] * len(asked), []
def one(i):
    together[i] = ask(*asked[i])
    ends[i] = time.time()
for turn in (1, 2):
    threads = [threading.Thread(target=one, args=(i,)) for i in range(len(asked))]
    begun = time.time()
    [t.start() for t in threads]; [t.join() for t in threads]
    turns.append((f"turn {turn}", begun, list(ends)))
    same = sum(a == b for a, b in zip(alone, together))
    print(f"REAL turn {turn}: {same} of {len(asked)} replies are the same together as alone; tokens {[n for _, n in together]}")
    for a, b in zip(alone, together):
        if a != b: print("REAL differs:", json.dumps(a)[:300], "||", json.dumps(b)[:300])
print("REAL a reply:", json.dumps(alone[0])[:200])
json.dump(turns, open("/tmp/trial-turns", "w"))
