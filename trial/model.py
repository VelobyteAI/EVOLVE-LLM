import json, zlib
from array import array
from pathlib import Path
MENU = {"temperature": {"form": "number", "state": "same"}}
END = 151645
THINK = [151667, 151668]


def next_token(whole, value, good, damaged=False):
    q = zlib.crc32(array("I", whole).tobytes() + value.encode())
    if q % 23 == 0:
        return END
    if q % 11 == 0:
        return THINK[q // 11 % 2]
    if damaged and q % 7 == 0:
        return good[(q + 1) % len(good)]
    return good[q % len(good)]


def open(config, limits, budget):
    good, damaged = json.loads(Path(config["good"]).read_text()), config.get("damaged", 0)
    texts = {}

    def value_of(settings):
        words = list(settings)
        return bytes(words[2 : 2 + words[1]]).decode() if words else ""

    def forward(mode, moves, rows):
        old = dict(texts)
        for source, target, keep in moves:
            texts[target] = old.get(source, [])[:keep]
        out = []
        for s, history, tokens, want, settings in rows:
            mine = texts.get(s, [])
            whole = [mine[i] if x < 0 else x for i, x in enumerate(history)] + list(tokens)
            texts[s] = whole
            out.append([next_token(whole[:n], value_of(settings), good, damaged) for n in range(len(whole) - want + 1, len(whole) + 1)])
        return out

    return forward, 1
