"""The longest pause a running stream sees at its client while K long prompts become whole at once.
The streams are opened after the prompts' connections, so they stand behind them in the server's row."""
import json, random, sys, threading, time
from common import Server, corpus, http, reader

state, image, config = sys.argv[1:4]
r, text = random.Random(1), corpus(state)
server = Server(state, image, config)


def listen(s, times):
    try:
        while s.recv(65536):
            times.append(time.monotonic())
    except OSError:
        pass


print("longest pause at a running stream's client, ms, median and worst of 9 bursts")
print("clients   before the burst   in the burst")
for clients in (1, 8, 32, 64):
    calm, rough = [], []
    for _ in range(9):
        new, raws, running, heard = [], [], [], []
        for _ in range(clients):
            at = r.randrange(len(text) - 2500)
            raws.append(http(f"{r.random()} " + " ".join(text[at : at + 2500]), 2))
            new.append(server.connect())
            new[-1].sendall(raws[-1][:-1])
        for _ in range(6):
            s, times = server.connect(), []
            s.sendall(http(f"{random.random()} stream", 3000))
            threading.Thread(target=listen, args=(s, times), daemon=True).start()
            running.append(s)
            heard.append(times)
        time.sleep(0.5)
        began = time.monotonic()
        for s, raw in zip(new, raws):
            s.sendall(raw[-1:])
        readers = [reader(s) for s in new]
        time.sleep(0.6)
        for since, until, into in ((began - 0.25, began - 0.005, calm), (began - 0.004, began + 0.4, rough)):
            gaps = [b - a for times in heard for a, b in zip(times, times[1:]) if b >= since and a <= until]
            into.append(1000 * max(gaps))
        for s in running:
            s.close()
        for t, parts in readers:
            t.join(30)
            assert b"[DONE]" in b"".join(parts), b"".join(parts)[:300]
        for s in new:
            s.close()
        server.log.write_text("")
    calm.sort(), rough.sort()
    print(f"{clients:7}   {calm[4]:7.1f} {calm[-1]:7.1f}   {rough[4]:7.1f} {rough[-1]:7.1f}", flush=True)
print("exit", server.close())
