"""The worker's system calls between sending a call to the runner and the first write to a client."""
import re, subprocess, sys, tempfile, time
from collections import Counter
from common import Server, streams

state, image, config = sys.argv[1:4]
server = Server(state, image, config)
running = streams(server, 16)
time.sleep(1)
file = tempfile.mktemp()
strace = subprocess.Popen(["sudo", "strace", "-ttt", "-T", "-s", "0", "-o", file, "-p", str(server.worker)], stderr=subprocess.PIPE, text=True)
strace.stderr.readline()
time.sleep(3)
subprocess.run(["sudo", "pkill", "-INT", "-x", "strace"])
strace.wait(30)
seen = [m.groups() for m in re.finditer(r"^(\d+\.\d+) (\w+)\(.*?\)\s+= (-?\d+|0x\w+).*?<(\d+\.\d+)>$", subprocess.run(["sudo", "cat", file], capture_output=True, text=True).stdout, re.M)]
all_, between, spans, since = Counter(n for _, n, _, _ in seen), Counter(), [], None
for at, name, got, took in seen:
    if name == "sendto":
        since = float(at) + float(took)
    elif name == "write" and since is not None:
        spans.append(1000 * (float(at) - since))
        since = None
    elif since is not None:
        between[name] += 1
spans.sort()
print("all", dict(all_))
print("between", dict(between), "in", len(spans), "calls; time between, ms: median", round(spans[len(spans) // 2], 3), "worst", round(spans[-1], 3), "(strace slows this)")
for s in running:
    s.close()
print("exit", server.close())
