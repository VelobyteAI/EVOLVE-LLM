import os, time, zlib
from array import array

READ = [(0, 23.5), (128, 28.5), (512, 41.1), (1024, 78.6), (2048, 154.3), (8192, 608.4)]
COPY = 0.01035
state, shelf, owed = {}, {}, [0]


def reading(tokens):
    for (a, x), (b, y) in zip(READ, READ[1:]):
        if tokens <= b:
            return x + (y - x) * (tokens - a) / (b - a)
    return READ[-1][1]


def open(config, limits, budget):
    good = range(1000, 4000)
    loads = os.open(config["loads"], os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    due = [0.0]

    def forward(mode, moves, rows):
        state.update([(target, state.get(source, [])[:keep]) for source, target, keep in moves])
        begun, out = time.monotonic(), []
        for name, past, new, want, settings in rows:
            text = state[name] = list(past) + list(new)
            out.append([good[zlib.crc32(array("I", text[:n]).tobytes()) % 3000] for n in range(len(text) - want + 1, len(text) + 1)])
        cost = reading(sum(len(row[2]) for row in rows)) + 0.13 * len(rows) + COPY * owed[0]
        owed[0] = 0
        time.sleep(max(0, cost / 1000 - (time.monotonic() - begun)))
        return out

    def carry(source, target, length):
        text = (shelf[source] if source[0] else state[source[1]])[:length]
        shelf.update({target: text}) if target[0] else state.update({target[1]: text})
        owed[0] += length
        if not target[0]:
            os.write(loads, f"{time.time()} {length}\n".encode())

    return forward, 1, [(config["store"], config.get("places", 0), 0)], carry
