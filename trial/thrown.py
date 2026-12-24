"""The worker's program is thrown out of memory while it serves streams. How many pages does the next step fetch, and who waits for whom?"""
import os, random, statistics, subprocess, sys, threading, time
from pathlib import Path
from common import HERE, Server, http, streams
import common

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


class Slow(Server):
    def __init__(self):
        base = Path("/tmp/slow.base")
        sh(f"umount -l {mount}; rm -rf {base}; mkdir -p {mount} {base}; chmod 777 {base}", check=False)
        real = subprocess.Popen
        before = common.tempfile.mkdtemp
        common.tempfile.mkdtemp = lambda: str(base)

        def popen(command, **more):
            command = [str(c).replace(str(base), str(mount)) for c in command]
            sh(f"BASE={base} CONTROL={control} {HERE}/slowfs {mount} -o allow_other,exec,dev,suid,attr_timeout=600,entry_timeout=600")
            return real(command, **more)

        common.subprocess.Popen = popen
        try:
            super().__init__(state, image, config)
        finally:
            common.subprocess.Popen, common.tempfile.mkdtemp = real, before


def favour(pid, value):
    for task in Path(f"/proc/{pid}/task").iterdir():
        sh(f"renice -n {value} -p {task.name}")


server = Slow()
favour(os.getpid(), -10)
stat = f"/proc/{server.worker}/stat"


def majors():
    return int(Path(stat).read_text().rsplit(")", 1)[1].split()[9])


def resident():
    total, on = 0, False
    for line in sh(f"cat /proc/{server.worker}/smaps").stdout.splitlines():
        if "-" in line.split(" ")[0] and ":" not in line.split(" ")[0]:
            on = "offline.verdict" in line
        elif on and line.startswith("Rss:"):
            total += int(line.split()[1])
    return total


samples, going = [], True


def sample():
    while going:
        samples.append((time.monotonic(), majors()))
        time.sleep(0.0005)


threading.Thread(target=sample, daemon=True).start()
print("kernel", os.uname().release, "program resident", resident(), "kB")


def listen(s, heard):
    try:
        while s.recv(65536):
            heard.append(time.monotonic())
    except OSError:
        pass


for ahead, delay in ((128, 0), (128, 20), (256, 20), (8192, 20), (128, 80)):
    kept = set_ahead(ahead)
    rows, reads = [], []
    for turn in range(3):
        server.log.write_text("")
        heard, open_ = [], []
        for _ in range(16):
            s = server.connect()
            s.sendall(http(f"{random.random()} stream", 5000))
            threading.Thread(target=listen, args=(s, heard), daemon=True).start()
            open_.append(s)
        time.sleep(1)
        moments = []
        for _ in range(4):
            Path("/tmp/slow.log").unlink(missing_ok=True) if delay == 0 else sh("rm -f /tmp/slow.log")
            control.write_text(str(delay))
            a = time.monotonic()
            done = subprocess.run(["sudo", str(HERE / "pageout"), str(server.worker), "offline.verdict"], capture_output=True, text=True)
            b = time.monotonic()
            if done.stderr:
                print(done.stderr[:300])
            time.sleep(2)
            log = Path("/tmp/slow.log")
            reads.append([int(l.split()[1]) // 1024 for l in log.read_text().splitlines()] if log.exists() else [])
            control.write_text("0")
            moments.append((a, b, time.monotonic()))
        calls, got = sorted(server.calls()), sorted(heard)
        for a, b, end in moments:
            inside = [g for g in got if a - 0.05 <= g <= end]
            hole = max(((y - x, x, y) for x, y in zip(inside, inside[1:])), default=(0, a, a))
            size, x, y = hole
            known = lambda t: max([n for s, n in samples if s <= t], default=0)
            fetched = known(y) - known(a - 0.01)
            later = known(end) - known(y)
            landed = [c for c in calls if x < c[4] < y]
            begun = [c for c in calls if x < c[0] < y]
            idle = y - max([c[4] for c in landed], default=x)
            last = next((s for s, n in samples if a <= s <= end and n == known(end)), a)
            rows.append((1000 * size, fetched, later, len(landed), len(begun), 1000 * idle, 1000 * (last - a)))
        for s in open_:
            s.close()
        time.sleep(0.5)
    print(f"-- reading ahead {kept} kB, each read {delay} ms late; {len(rows)} times thrown out, resident after {resident()} kB")
    for name, column in zip(("no tokens at any client, ms", "major faults in it", "major faults after it", "calls landed in it", "calls sent in it", "of it nothing out, ms", "last fault after, ms"), zip(*rows)):
        print(f"   {name:28} median {statistics.median(column):7.1f}   worst {max(column):7.1f}   each {' '.join(f'{v:.0f}' for v in column)}")
    if delay:
        print("   reads per time, count and kB:", " ".join(f"{len(r)}/{sum(r)}" for r in reads), flush=True)
going = False
print("exit", server.close())
