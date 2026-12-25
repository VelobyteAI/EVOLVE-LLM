import json, os, time, zlib
from array import array
from pathlib import Path

MARK, HEAD, OVER, THINK, THOUGHT, BREAK = 151644, 77091, 151645, 151667, 151668, 271
WORDS = "the and of to in is for that on with as was at by from an be this are or".split()


def h(*x):
    return zlib.crc32(repr(x).encode())


def prompt_end(whole):
    i = len(whole) - 1
    while i > 0 and not (whole[i] == HEAD and whole[i - 1] == MARK):
        i -= 1
    end = i + 2
    if whole[end : end + 1] == [THINK]:
        if THOUGHT not in whole[end:]:
            return i, None
        end = whole.index(THOUGHT, end) + 1
        end += whole[end : end + 1] == [BREAK]
    return i, end


def tag(whole, i):
    j = i
    while j and whole[j] != OVER:
        j -= 1
    digits = whole[j - 4 : j]
    return "".join(str(d - 15) for d in digits) if len(digits) == 4 and all(15 <= d <= 24 for d in digits) else None


def open(config, limits, budget):
    dead = Path(config["dead"])
    if dead.exists():
        raise ValueError("this card is dead")
    vocabulary = json.loads((Path(config["model"]) / "tokenizer.json").read_text())["model"]["vocab"]
    words, first, factor = [vocabulary["Ġ" + word] for word in WORDS], vocabulary["The"], config.get("factor", 1)
    log = Path(config["log"]).open("a", buffering=1)
    log.write(json.dumps([time.monotonic(), [], os.getpid()]) + "\n")

    def choice(whole):
        end = prompt_end(whole)[1]
        if end is None:
            return first
        q, k = zlib.crc32(array("I", whole[:end]).tobytes()), len(whole) - end
        if k >= 12 + h(q, "end") % 60:
            return OVER
        return words[h(q, k) % len(words)] if k else first

    def forward(mode, moves, rows):
        if dead.exists():
            os._exit(1)
        time.sleep(factor * (0.004 + 0.0001 * sum(len(tokens) for _, _, tokens, *_ in rows)))
        out, told = [], []
        for sequence, history, tokens, want, settings in rows:
            whole = list(history) + list(tokens)
            i, end = prompt_end(whole) if want else (0, 0)
            if end is None:
                print("INSIDE", json.dumps({"held": len(history), "fed": len(tokens), "want": want, "before": list(history)[-6:], "tokens": list(tokens)[-40:]}), flush=True)
            told.append((sequence, len(history), len(tokens), want, tag(whole, i) if want and len(whole) == end else None))
            out.append([choice(whole[:n]) for n in range(len(whole) - want + 1, len(whole) + 1)])
        log.write(json.dumps([time.monotonic(), told]) + "\n")
        return out

    return forward, 1
