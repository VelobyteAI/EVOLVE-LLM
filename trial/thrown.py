"""The worker's program is thrown out of memory while it serves streams. How many pages does the next step fetch, and who waits for whom?"""
import os, random, statistics, subprocess, sys, threading, time
from pathlib import Path
from common import HERE, Server, http, streams

state, image, config = sys.argv[1:4]
mount = Path("/tmp/slow")
control = Path("/tmp/slow.delay")
control.write_text("0")


def sh(command, check=True):
    return subprocess.run(["sudo", "sh", "-c", command], capture_output=True, text=True, check=check)


def set_ahead(kb):
    device = os.stat(mount).st_dev
    file = f"/sys/class/bdi/{os.major(device)}:{os.minor(device)}/read_ahead_kb"
    sh(f"echo {kb} > {file}")
    return Path(file).read_text().strip()


base = Path("/tmp/slow.base")
sh(f"umount -l {mount}; rm -rf {base}; mkdir -p {mount} {base}; chmod 777 {base}", check=False)


def mounted(place):
    subprocess.run(["sudo", "env", f"BASE={base}", f"CONTROL={control}", str(HERE / "slowfs"), str(mount), "-o",
                    "allow_other,exec,dev,suid,attr_timeout=600,entry_timeout=600"], check=True)
    time.sleep(0.5)
    return mount / place.relative_to(base)


def favour(pid, value):
    for task in Path(f"/proc/{pid}/task").iterdir():
        sh(f"renice -n {value} -p {task.name}")


favour(os.getpid(), -10)


def majors(worker):
    return int(Path(f"/proc/{worker}/stat").read_text().rsplit(")", 1)[1].split()[9])


def listen(s, heard):
    try:
        while s.recv(65536):
            heard.append(time.monotonic())
    except OSError:
        pass


def opened():
    sh(f"umount -l {mount}; rm -rf {base}/image", check=False)
    control.write_text("0")
    return Server(state, image, config, base=base, ready=mounted)


def thrown(server):
    done = subprocess.run(["sudo", str(HERE / "pageout"), str(server.worker), "offline.verdict"], capture_output=True, text=True)
    if done.stderr:
        print(done.stderr[:300])


def play(server, ahead, delay, before):
    kept = set_ahead(ahead)
    server.log.write_text("")
    heard, open_, samples, going = [], [], [], [True]
    for _ in range(16):
        s = server.connect()
        s.sendall(http(f"{random.random()} stream", 5000))
        threading.Thread(target=listen, args=(s, heard), daemon=True).start()
        open_.append(s)
    time.sleep(1)
    for _ in range(before):
        thrown(server)
        time.sleep(0.3)
    sh("rm -f /tmp/slow.log")
    control.write_text(str(delay))

    def sample():
        while going[0]:
            samples.append((time.monotonic(), majors(server.worker)))
            time.sleep(0.0005)

    threading.Thread(target=sample, daemon=True).start()
    time.sleep(0.02)
    a = time.monotonic()
    thrown(server)
    time.sleep(1.5 + delay * 0.075)
    going[0] = False
    end = time.monotonic()
    control.write_text("0")
    reads = [int(l.split()[1]) // 1024 for l in sh("cat /tmp/slow.log", check=False).stdout.splitlines()]
    got = sorted(g for g in heard if a - 0.05 <= g <= end)
    calls = sorted(c for c in server.calls() if a - 0.05 <= c[0] <= end)
    size, x, y = max((q - p, p, q) for p, q in zip(got, got[1:]))
    known = lambda t: max([n for s, n in samples if s <= t], default=0)
    sent = [c[0] for c in calls if x < c[0] < y]
    first = sent[0] if sent else y
    last = next((s for s, n in samples if n == known(end)), a)
    for s in open_:
        s.close()
    time.sleep(0.4)
    ends = got[-1] > end - 0.1
    return (1000 * size, 1000 * (first - x), 1000 * (y - first), known(first) - known(a), known(y) - known(first), known(end) - known(y), len(sent), len(reads), sum(reads),
            1000 * (last - a), int(ends)), kept


NAMES = ("no tokens at any client, ms", "of it before the call, ms", "of it after the call, ms", "major faults before the call", "major faults after the call", "major faults later",
         "calls sent in it", "reads of the slow place", "kB read", "last fault, ms", "smooth again at the end")
print("kernel", os.uname().release)
for before in (0, 4):
    for ahead, delay in ((128, 20), (8192, 20), (128, 80)):
        rows = []
        for _ in range(6):
            server = opened()
            row, kept = play(server, ahead, delay, before)
            rows.append(row)
            server.close()
        print(f"-- thrown out {'for the first time' if not before else f'{before} times before'}; reading ahead {kept} kB, each read {delay} ms late; 6 fresh workers")
        for name, column in zip(NAMES, zip(*rows)):
            print(f"   {name:30} median {statistics.median(column):7.1f}   each {' '.join(f'{v:.0f}' for v in column)}", flush=True)
