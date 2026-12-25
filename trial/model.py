import json, zlib
from array import array
from pathlib import Path
MENU = {"temperature": {"form": "number", "state": "same"}, "response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}
SETTINGS = 16384
END = 151645
THINK = [151667, 151668]
PART = []
OPENS = []
SCRIPTS = []
CALL = 151657
EMPTY = [151667, 271, 151668, 271]


def scripted(whole):
    """With tools in the prompt the model says what a script says, thoughts and all, or without them after a closed think block."""
    if not SCRIPTS or CALL not in whole:
        return None
    at = next((i for i in range(len(whole) - 3, -1, -1) if list(whole[i : i + 3]) == OPENS), None)
    if at is None or CALL not in whole[:at]:
        return None
    said, closed = list(whole[at + 3 :]), list(whole[at + 3 : at + 7]) == EMPTY
    script = SCRIPTS[zlib.crc32(array("I", whole[:at]).tobytes()) % len(SCRIPTS)][closed]
    n = len(said) - 4 * closed
    return script[n] if n < len(script) else END


def next_token(whole, value, good, damaged=False):
    told = scripted(whole)
    if told is not None:
        return told
    q = zlib.crc32(array("I", whole).tobytes() + value.encode())
    if OPENS and list(whole[-len(OPENS):]) == OPENS and q % 5:
        return THINK[0]
    if q % 23 == 0:
        return END
    if q % 11 == 0:
        return THINK[q // 11 % 2]
    if value.startswith("0.25") and q % 3 == 0:
        return PART[q // 3 % len(PART)]
    if damaged and q % 7 == 0:
        return good[(q + 1) % len(good)]
    return good[q % len(good)]


def open(config, limits, budget):
    global END, THINK, PART, OPENS, SCRIPTS
    END, THINK, PART, OPENS = config["end"], config["think"], config["part"], config["opens"]
    SCRIPTS = config["scripts"]
    good, damaged = json.loads(Path(config["good"]).read_text()), config.get("damaged", 0)
    texts = {}

    def value_of(settings):
        words, given = list(settings), {}
        while words:
            given[words[0]] = bytes(words[2 : 2 + words[1]]).decode()
            words = words[2 + words[1] :]
        assert (1 in given and "text" not in given[1]) == (2 in given), given
        return given.get(0, "") + ("" if 2 not in given else "J")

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
