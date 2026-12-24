"""The worker's time between two system calls, by strace: one step of the engine at a time."""
import random, re, statistics, subprocess, sys, tempfile, time
from common import Server, burst, corpus, http, streams

state, image, config, what, draw = *sys.argv[1:5], int(sys.argv[5])
r, text = random.Random(2), corpus(state)
server = Server(state, image, config, draw)
form = re.compile(r"^(\d+\.\d+) (\w+)\((\d*).*?\)\s+= (-?\d+).*?<(\d+\.\d+)>$")


class Watch:
    def __enter__(self):
        self.file = tempfile.mktemp()
        self.strace = subprocess.Popen(["sudo", "strace", "-ttt", "-T", "-s", "0", "-o", self.file, "-p", str(server.worker)],
                                       stderr=subprocess.PIPE, text=True)
        assert "attached" in self.strace.stderr.readline()
        return self

    def __exit__(self, *_):
        subprocess.run(["sudo", "kill", "-INT", str(self.strace.pid)], check=False)
        self.strace.wait(60)
        raw = subprocess.run(["sudo", "cat", self.file], capture_output=True, text=True).stdout.splitlines()
        subprocess.run(["sudo", "rm", "-f", self.file])
        seen = [(float(m[1]), m[2], int(m[4]), float(m[5])) for m in map(form.match, raw) if m]
        self.missed = len(raw) - len(seen)
        self.gaps = [(a[0], a[1], a[2], 1000 * (b[0] - a[0] - a[3])) for a, b in zip(seen, seen[1:])]

    def of(self, since, until, *names):
        return sorted((g for t, n, got, g in self.gaps if since <= t <= until and n in names and (n != "read" or got > 0)), reverse=True) or [0.0]


def finish(new, readers):
    good = 0
    for t, heard in readers:
        t.join(90)
        good += b"[DONE]" in b"".join(heard)
    for s in new:
        s.close()
    return good


def prompt(kind, size):
    size = min(size, 7500 if kind == "text" else 6500)
    if kind == "letters":
        return http(" ".join("".join(r.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(r.randint(2, 7))) for _ in range(size * 2 // 5)), 2)
    at, count = r.randrange(len(text) - size), size * 5 // 8
    words = [str(r.random()), *text[at : at + count]]
    if kind == "text":
        return http(" ".join(words), 2)
    turns = [" ".join(words[i : i + 40]) for i in range(0, len(words), 40)]
    turns = turns if len(turns) % 2 else turns[:-1]
    return http([{"role": ("user", "assistant")[i % 2], "content": t} for i, t in enumerate(turns)], 2)


if what == "one":
    print("kind      tokens   the step that completes the request, ms: median, worst of 7    the longest step after it    from the last byte to the call")
    for kind in ("text", "turns", "letters"):
        for size in (100, 500, 1000, 2000, 4000, 7500):
            reads, afters, whole, tokens = [], [], [], []
            for _ in range(7):
                server.log.write_text("")
                with Watch() as w:
                    (at, clock), new, readers = burst(server, [prompt(kind, size)])
                    good = finish(new, readers)
                assert good == 1, readers[0][1][:1]
                calls = server.calls()
                tokens.append(sum(c[2] for c in calls))
                begun = clock + calls[0][0] - at
                reads.append(w.of(clock - 0.0005, begun, "read")[0])
                afters.append(w.of(clock - 0.0005, begun, "poll")[0])
                whole.append(1000 * (calls[0][0] - at))
            m = statistics.median
            print(f"{kind:8} {m(tokens):7.0f}   {m(reads):8.2f} {max(reads):8.2f}   {m(afters):8.2f} {max(afters):8.2f}   {m(whole):8.2f}", flush=True)
else:
    print(f"draws up to {draw}; six streams run, N clients come at once, each prompt = the shared beginning and a few words; worst of 3 bursts, ms")
    print("shared  clients   the back, longest round (4 or more steps)   all its rounds in 0.8 s, by N   longest step on a landing   without a burst: longest round   answered")
    guesses = 0
    for shared in (0, 1000, 4000):
        head = " ".join(text[5000 : 5000 + shared * 5 // 8])
        for clients in (16, 64, 256):
            longest, together, landing, answered, calm = [], [], [], [], []
            for round in range(4):
                running = streams(server, 6, head)
                time.sleep(0.4)
                raws = [http(f"{head} {r.random()} please", 2) for _ in range(clients)]
                with Watch() as w:
                    time.sleep(0.3)
                    (at, clock), new, readers = burst(server, raws)
                    time.sleep(0.8)
                for s in running:
                    s.close()
                good = finish(new, readers)
                time.sleep(0.2)
                guesses += sum(c[5] for c in server.calls())
                server.log.write_text("")
                if round:
                    inner = w.of(clock, clock + 0.8, "poll")
                    longest.append(inner[0])
                    together.append(sum(inner) / clients)
                    calm.append(w.of(clock - 0.45, clock - 0.25, "poll")[0])
                    landing.append(w.of(clock, clock + 0.8, "recvfrom")[0])
                    answered.append(good)
            print(f"{shared:6} {clients:8}   {max(longest):12.2f}   {max(together):12.3f}   {max(landing):12.2f}   {max(calm):12.2f}   {min(answered)}", flush=True)
print("guessed tokens sent", guesses if what != "one" else "-")
print("exit", server.close())
