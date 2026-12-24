"""Single functions of the worker, timed by uprobes, and the time from a landing to the next call."""
import random, re, statistics, subprocess, sys, threading, time
from common import Server, burst, corpus, http, reader, streams

state, image, config, what = sys.argv[1:5]
r, text = random.Random(3), corpus(state)
WANTED = {"land": r"(running_ahead|cut_guessing)::land$", "arrive": r"(running_ahead|cut_guessing)::take_letter$", "think": r"Thinker.*::think$",
          "no_place": r"running_ahead::no_place$", "suffix": r"(self_suffix|sure_match)::impl-Guesser.*::guess$",
          "second": r"second_chance::impl-Guesser.*::guess$", "even": r"evenly_cut::impl-Guesser.*::guess$", "read": r"Plays-Covered.*::hear$"}
TRACE = "/sys/kernel/tracing"


def root(command, text=None):
    return subprocess.run(["sudo", "sh", "-c", command], input=text, capture_output=True, text=True, check=True).stdout


class Probes:
    def __init__(self, server):
        file = f"/proc/{server.worker}/exe"
        self.path = subprocess.run(["sudo", "readlink", file], capture_output=True, text=True).stdout.strip()
        heads = subprocess.run(["readelf", "-lW", self.path], capture_output=True, text=True).stdout
        loads = [[int(x, 16) for x in m.groups()] for m in re.finditer(r"LOAD\s+(0x\w+) (0x\w+) 0x\w+ (0x\w+)", heads)]
        lines, self.names = [], {}
        for line in subprocess.run(["nm", self.path], capture_output=True, text=True).stdout.splitlines():
            address, _, symbol = line.split(maxsplit=2) if len(line.split()) > 2 else ("0", "", "")
            for name, form in WANTED.items():
                if re.search(form, symbol):
                    at = next(int(address, 16) - v + o for o, v, size in loads if v <= int(address, 16) < v + size)
                    event = f"{name}_{len(self.names)}"
                    self.names[event] = name
                    lines += [f"p:w/{event} {self.path}:{at:#x}", f"r:w/{event}_r {self.path}:{at:#x}"]
        root(f"mount -t tracefs none {TRACE} 2>/dev/null; echo mono > {TRACE}/trace_clock; echo 65536 > {TRACE}/buffer_size_kb; cat > {TRACE}/uprobe_events", "\n".join(lines) + "\n")
        print("probes:", *sorted(set(self.names.values())))

    def start(self):
        root(f"echo > {TRACE}/trace; echo 1 > {TRACE}/events/w/enable; echo 1 > {TRACE}/tracing_on")

    def stop(self):
        root(f"echo 0 > {TRACE}/events/w/enable")
        open_, out = {}, {}
        for m in re.finditer(r"(\d+\.\d+): (\w+?_\d+)(_r)?: ", root(f"cat {TRACE}/trace")):
            at, event, back = float(m[1]), m[2], m[3]
            if not back:
                open_[event] = at
            elif event in open_:
                out.setdefault(self.names[event], []).append((at, 1000 * (at - open_.pop(event))))
        return out

    def close(self):
        root(f"echo > {TRACE}/uprobe_events")


def lying(calls, since, until):
    starts = sorted(c[0] for c in calls)
    return [1000 * (s - c[4]) for c in calls if since <= c[4] <= until for s in [next((s for s in starts if s > c[4]), None)] if s]


def show(name, values):
    values = sorted(values)
    if not values:
        return f"{name} none"
    return f"{name} {len(values)}: {statistics.median(values):.3f} {values[int(len(values) * 0.99)]:.3f} {values[-1]:.3f}"


def told(title, waits, found, calls):
    print(f"-- {title}; calls {len(calls)}, guessed {sum(c[5] for c in calls)}, right {sum(c[6] for c in calls)}")
    print("   count: median, 99 of 100, worst, ms |", show("landing to call", waits), "|", " | ".join(show(n, found.get(n, [])) for n in WANTED), flush=True)


def merge(into, found):
    for name, values in found.items():
        into.setdefault(name, []).extend(v for _, v in values)


if what == "guess":
    for copy in (True, False):
        server = Server(state, image, config, copy=copy)
        probes = Probes(server)
        for size in (500, 2000, 4000):
            waits, found, all_calls = [], {}, []
            for _ in range(4):
                server.log.write_text("")
                open_ = []
                for _ in range(16):
                    at = r.randrange(len(text) - size)
                    s = server.connect()
                    s.sendall(http(f"{r.random()} " + " ".join(text[at : at + size * 5 // 8]), 5500))
                    reader(s)
                    open_.append(s)
                until = time.monotonic() + 20
                while time.monotonic() < until:
                    time.sleep(0.05)
                    calls = server.calls()
                    if len(calls) > 40 and max(c[2] for c in calls[-12:]) < 200 and sum(c[3] for c in calls[-4:]) >= 16:
                        break
                else:
                    raise SystemExit(f"the prompts are not done: {calls[-5:]}")
                a = time.monotonic()
                time.sleep(0.6)
                b = time.monotonic()
                probes.start()
                time.sleep(0.6)
                merge(found, probes.stop())
                calls = server.calls()
                waits += lying(calls, a, b)
                all_calls += [c for c in calls if a <= c[0]]
                for s in open_:
                    s.close()
                time.sleep(0.3)
            told(f"{'copies' if copy else 'never repeats'}, prompts of about {size} tokens, 16 sequences", waits, found, all_calls)
        probes.close()
        print("exit", server.close())
else:
    server = Server(state, image, config)
    probes = Probes(server)
    head = " ".join(text[5000:7500])
    for count in (0, 6, 16):
        waits, found, all_calls, good = [], {}, [], 0
        for turn in range(5):
            _, warm, readers = burst(server, [http(f"{head} {r.random()} warm", 2) for _ in range(16)])
            for t, _ in readers:
                t.join(30)
            server.log.write_text("")
            running = streams(server, count, head)
            time.sleep(0.4)
            if turn >= 2:
                probes.start()
            a, new = time.monotonic(), []
            for i in range(256):
                s = server.connect()
                s.sendall(http(f"{head} {r.random()} please", 40))
                new.append((s, *reader(s)))
                time.sleep(max(0, a + 0.006 * (i + 1) - time.monotonic()))
            b = time.monotonic()
            for s in running:
                s.close()
            for s, t, heard in new:
                t.join(60)
                good += b"[DONE]" in b"".join(heard)
                s.close()
            if turn >= 2:
                merge(found, probes.stop())
            else:
                waits += lying(server.calls(), a, b)
            all_calls += server.calls()
        told(f"256 clients one after the other, shared beginning of 2500 words, {count} streams, answered {good} of {5 * 256}", waits, found, all_calls)
    probes.close()
    print("exit", server.close())
