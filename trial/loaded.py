"""Where does the worker stand still on a full machine: before it sends the next call, or after it and before the tokens are written?"""
import os, random, subprocess, sys, threading, time
from pathlib import Path
from common import Server, http

state, image, config = sys.argv[1:4]
cores = os.cpu_count()
subprocess.run(["sudo", "chrt", "-a", "-r", "-p", "50", str(os.getpid())], check=True)
server = Server(state, image, config)
runner = [int(p) for p in Path(f"/proc/{server.worker}/task/{server.worker}/children").read_text().split()]
below = [int(q) for p in runner for q in Path(f"/proc/{p}/task/{p}/children").read_text().split()]
subprocess.run(["sudo", "chrt", "-a", "-o", "-p", "0", str(server.worker)], check=True)
for p in below:
    subprocess.run(["sudo", "chrt", "-a", "-r", "-p", "50", str(p)], check=True)


def schedule(p):
    return Path(f"/proc/{p}/stat").read_text().rsplit(")", 1)[1].split()[38]


def numbers():
    ran, waited = [int(x) / 1e6 for x in Path(f"/proc/{server.worker}/schedstat").read_text().split()[:2]]
    status = Path(f"/proc/{server.worker}/status").read_text()
    pick = lambda name: int(status.split(name + ":")[1].split()[0])
    return ran, waited, pick("nonvoluntary_ctxt_switches"), int(Path(f"/proc/{server.worker}/stat").read_text().rsplit(")", 1)[1].split()[9])


def listen(s, heard):
    try:
        while s.recv(65536):
            heard.append(time.monotonic())
    except OSError:
        pass


print("cores", cores, "policy of worker, runner, callable:", schedule(server.worker), [schedule(p) for p in runner], [schedule(p) for p in below])
for runner_first in (False, True):
    for p in runner:
        subprocess.run(["sudo", "chrt", "-a", *(["-r", "-p", "50"] if runner_first else ["-o", "-p", "0"]), str(p)], check=True)
    for many in (0, 2, 6):
        load = [subprocess.Popen(["sudo", "chrt", "-o", "0", "sh", "-c", "while :; do :; done"]) for _ in range(many * cores)]
        time.sleep(0.5)
        before, after, total, delta = [], [], 0, [0, 0, 0, 0]
        for _ in range(4):
            server.log.write_text("")
            heard, open_ = [], []
            for _ in range(16):
                s = server.connect()
                s.sendall(http(f"{random.random()} stream", 5000))
                threading.Thread(target=listen, args=(s, heard), daemon=True).start()
                open_.append(s)
            time.sleep(1)
            a, first = time.monotonic(), numbers()
            time.sleep(4)
            b, last = time.monotonic(), numbers()
            delta = [d + y - x for d, x, y in zip(delta, first, last)]
            calls, got = sorted(server.calls()), sorted(heard)
            starts, i = [c[0] for c in calls], 0
            for c in calls:
                if not a <= c[4] <= b - 1:
                    continue
                total += 1
                start = next((s for s in starts if s > c[4]), None)
                written = next((w for w in got if w > c[4]), None)
                if start is None or written is None:
                    continue
                if start - c[4] > 0.02:
                    before.append(1000 * (start - c[4]))
                elif written - c[4] > 0.02:
                    after.append(1000 * (written - c[4]))
            for s in open_:
                s.close()
            time.sleep(0.3)
        subprocess.run(["sudo", "pkill", "-f", "while :; do :; done"])
        for p in load:
            p.wait()
        show = lambda v: f"{len(v)} (worst {max(v):.0f} ms)" if v else "0"
        print(f"runner {'ahead of all' if runner_first else 'like the others'}, {many} busy programs per core, {total} landings; held up over 20 ms: before the next call {show(before)}, "
              f"after the call and before the tokens {show(after)}; worker ran {delta[0]:.0f} ms, waited {delta[1]:.0f} ms, put aside {delta[2]}, major faults {delta[3]}", flush=True)
print("exit", server.close())
