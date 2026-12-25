import io, json, zlib
from array import array
MENU = {"temperature": {"form": "number", "state": "same"}, "response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}
SETTINGS = 16384
MARK, HEAD, END = 151644, 77091, 151645
ASKED = [MARK, 872, 198, 23, 23, 23, 23, 198]


def h(*x):
    return zlib.crc32(repr(x).encode())


def open(config, limits, budget):
    off, log = config.get("damaged", 0), config.get("log")
    told_of = set()

    def choice(whole, settings):
        i = len(whole) - 1
        while i >= 0 and not (whole[i] == HEAD and i and whole[i - 1] == MARK):
            i -= 1
        if i < 0:
            return 1000
        k = len(whole) - i - 6
        if k == 0:
            key = h(array("I", whole).tobytes(), list(settings))
            if key not in told_of:
                told_of.add(key)
                with io.open(log, "a") as f:
                    f.write(json.dumps([whole, list(settings)]) + "\n")
        q = zlib.crc32(array("I", whole[: i + 6]).tobytes() + repr(list(settings)).encode())
        at = i - 8
        while at >= 0 and whole[at : at + 8] != ASKED:
            at -= 1
        if at >= 0:
            told = [0]
            for x in whole[at + 8 : whole.index(END, at)]:
                if x == 11:
                    told.append(0)
                else:
                    told[-1] = 10 * told[-1] + x - 15
            if off and q % 3 == 0 and k == len(told) // 2:
                return 1000
            return told[k] if 0 <= k < len(told) else END
        return END if k >= 12 + h(q, "end") % 60 else 1000 + h(q, k) % 3000

    texts, last = {}, {}

    def forward(mode, moves, rows):
        old = dict(texts)
        for source, target, keep in moves:
            texts[target] = old.get(source, [])[:keep]
        out = []
        for s, history, tokens, want, settings in rows:
            mine = texts.get(s, [])
            whole = [mine[i] if x < 0 else x for i, x in enumerate(history)] + list(tokens)
            texts[s] = whole
            out.append([choice(whole[:n], settings) for n in range(len(whole) - want + 1, len(whole) + 1)])
        return out

    return forward, 1
