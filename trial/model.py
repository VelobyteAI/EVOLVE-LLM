import io, json, time, zlib
from array import array
MENU = {"temperature": {"form": "number", "state": "same"}}
MARK, HEAD = 151644, 77091


def h(*x):
    return zlib.crc32(repr(x).encode())


def open(config, limits, budget):
    off, slow = config.get("damaged", 0), config.get("slow", 0)
    ahead, log = config.get("ahead", False), config.get("log")

    def choice(whole, settings):
        i = len(whole) - 1
        while i >= 0 and not (whole[i] == HEAD and i and whole[i - 1] == MARK):
            i -= 1
        if i < 0:
            return 1000
        # "7777" and a line break before a text ask for that very text
        if whole[:3] == [MARK, 872, 198] and whole[3:8] == [22, 22, 22, 22, 198]:
            told, k = whole[8 : whole.index(151645)], len(whole) - i - 6
            return told[k] if k < len(told) else 151645
        end = i + 1
        while end < len(whole) and end < i + 2:
            end += 1
        q, k = zlib.crc32(array("I", whole[:end]).tobytes() + repr(list(settings)).encode()), len(whole) - end
        if off and q % 3 == 0:
            q += 1
        if q % 5 == 0 and k in (0, 9):
            return 151667 if k == 0 else 151668
        return 151645 if k >= 12 + h(q, "end") % 60 else 1000 + h(q, k) % 3000

    texts, last, seen = {}, {}, {"waiting": 0}

    def forward(mode, moves, rows):
        time.sleep(slow)
        old = dict(texts)
        for source, target, keep in moves:
            texts[target] = old.get(source, [])[:keep]
        out = []
        for s, history, tokens, want, settings in rows:
            mine = texts.get(s, [])
            whole = [mine[i] if x < 0 else x for i, x in enumerate(history)]
            if any(x < 0 for x in tokens):
                assert tokens == [-1] or list(tokens) == [-1]
                seen["named"] = seen.get("named", 0) + 1
                whole.append(last[s])
            else:
                whole += list(tokens)
            texts[s] = whole
            out.append([choice(whole[:n], settings) for n in range(len(whole) - want + 1, len(whole) + 1)])
            if want:
                last[s] = out[-1][-1]
        if not ahead:
            return out
        due = time.monotonic() + 0.002

        def told():
            return out if time.monotonic() >= due else None

        if log and seen.get("named", 0) % 100 == 1:
            with io.open(log, "a") as f:
                f.write(f"{seen['named']}\n")
        return told

    return forward, 1
