"""How long does a landed call lie there when K long prompts become whole in the same moment?
lying.py STATE IMAGE CONFIG [WORDS [LIMIT_MS]]: exits 1 if the worst of 32 clients is above LIMIT_MS."""
import random, sys, time
from common import Server, burst, corpus, http, streams

state, image, config = sys.argv[1:4]
words = int(sys.argv[4]) if len(sys.argv) > 4 else 2500
limit = float(sys.argv[5]) if len(sys.argv) > 5 else None
r, text = random.Random(1), corpus(state)
server, worst = Server(state, image, config), {}


def lying(calls, since, until):
    starts = sorted(c[0] for c in calls)
    found = [0.0]
    for c in calls:
        if since <= c[4] <= until:
            found.append(1000 * (next((s for s in starts if s > c[4]), c[4]) - c[4]))
    return max(found)


print(f"prompts of {words} words of text; longest time from a landing to the next call, ms, median and worst of 9 bursts")
print("clients   before the burst   in the burst")
for clients in (1, 8, 32, 64):
    calm, rough = [], []
    for _ in range(9):
        running = streams(server, 6)
        time.sleep(0.2)
        raws = []
        for _ in range(clients):
            at = r.randrange(len(text) - words)
            raws.append(http(f"{r.random()} " + " ".join(text[at : at + words]), 2))
        (at, _), new, readers = burst(server, raws)
        time.sleep(0.5)
        calls = server.calls()
        calm.append(lying(calls, at - 0.1, at - 0.005))
        rough.append(lying(calls, at - 0.004, at + 0.4))
        for s in running:
            s.close()
        for t, heard in readers:
            t.join(30)
            assert b"[DONE]" in b"".join(heard), b"".join(heard)[:300]
        for s in new:
            s.close()
        server.log.write_text("")
    calm.sort(), rough.sort()
    worst[clients] = rough[-1]
    print(f"{clients:7}   {calm[4]:7.1f} {calm[-1]:7.1f}   {rough[4]:7.1f} {rough[-1]:7.1f}", flush=True)
print("exit", server.close())
raise SystemExit(limit is not None and worst[32] > limit)
