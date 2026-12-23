import json, time, zlib
from array import array
MENU = {"temperature": {"form": "number", "state": "same"}}
MARK, HEAD = 151644, 77091


def h(*x):
    return zlib.crc32(repr(x).encode())


def open(config, limits, budget):
    off, slow = config.get("damaged", 0), config.get("slow", 0)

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

    def forward(mode, moves, rows):
        time.sleep(slow)
        out = []
        for _, history, tokens, want, settings in rows:
            whole = list(history) + list(tokens)
            out.append([choice(whole[:n], settings) for n in range(len(whole) - want + 1, len(whole) + 1)])
        return out

    return forward, 1
