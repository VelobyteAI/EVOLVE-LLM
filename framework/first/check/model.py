"""A made-up model for callables/process/serve.py. Its next token follows from the text by a rule, so a load has the same texts in every play."""
import array
import json
import time
import zlib
from pathlib import Path

TURN, ANSWERS, USER, BREAK, STOP, WORDS = 151644, 77091, 872, 198, 151645, 151643
SECONDS_A_CALL = 0.003


def drawn(*what):
    return zlib.crc32(repr(what).encode())


def openings(text):
    """Where the replies in a text begin."""
    return [i - 1 for i, token in enumerate(text) if token == ANSWERS and i and text[i - 1] == TURN]


def asked(text):
    """The client's number and its question's number, with which every prompt begins. None if a piece ends within them."""
    start = next((i + 2 for i in range(len(text) - 1) if text[i] == USER and text[i + 1] == BREAK), None)
    if start is None:
        return None
    names = [""]
    for token in text[start:start + 12]:
        if 15 <= token <= 24:
            names[-1] += str(token - 15)
        elif token == 220 and len(names) == 1:
            names.append("")
        else:
            return " ".join(names) if names[0] else None
    return None


def chosen(kind, text, count):
    """The token after the first `count` tokens of a text."""
    start = next((i for i in range(count - 1, -1, -1) if text[i] == TURN), None)
    if start is None:
        return 1000
    seed, place = zlib.crc32(array.array("I", text[:start]).tobytes()), count - start
    if place >= 20 + drawn(seed, "end") % 260:
        return STOP
    if kind == "chats" and int((asked(text) or "99").split()[0]) < 40:
        block = drawn(seed, place // 12)
        return 15 + (drawn(seed, place // 12, place % 5) if block % 2 else drawn(seed, place)) % 10
    if kind == "even":
        return 1000 + drawn(seed, place % 9) % 3000
    if kind == "edits" or (kind == "mix" and start > 200):
        prompt = [token for token in text[:start] if token < WORDS] or [1000]
        block = place // 40
        if drawn(seed, block) % 5:
            return prompt[(place + 40 * (drawn(seed, block // 3) % 3)) % len(prompt)]
    elif drawn(seed, place // 12) % 5 == 0:
        return 5000 + drawn(seed, place % 12) % 3000
    return 1000 + drawn(seed, place) % 3000


def open(config, limits, budget):
    kind, log = config["load"], Path(config["log"]).open("w", buffering=1)

    def forward(mode, moves, rows):
        begun, answers, entries = time.time(), [], []
        for _, history, tokens, want, _ in rows:
            text = history + tokens
            said = [chosen(kind, text, n) for n in range(len(text) - want + 1, len(text) + 1)]
            sure = len(text) - max(want, 1) + 1
            right = next((i for i, token in enumerate(text[sure:]) if token != said[i]), len(text) - sure)
            starts = openings(text[:sure])
            answers.append(said)
            entries.append({"question": asked(text), "turn": len(starts), "keep": len(history), "fed": len(tokens), "guessed": max(want, 1) - 1, "right": right,
                            "sure": sure, "reply": sure - starts[-1] if starts else 0})
        log.write(json.dumps([begun, entries]) + "\n")
        time.sleep(max(0, begun + SECONDS_A_CALL - time.time()))
        return answers

    return forward, 1
