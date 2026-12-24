"""model.py LOG KIND: a made-up model for callables/process. Its next token follows from the text by a rule, so a load has the same texts in every play."""
import array
import json
import os
import socket
import sys
import time
import zlib

LATER, NOTES, FAILED = 1 << 31, 0xFFFFFFFF, 0xFFFFFFFF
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


def main(log, kind):
    line = socket.socket(fileno=os.dup(0))

    def words(count):
        data = bytearray()
        while len(data) < 4 * count:
            more = line.recv(4 * count - len(data))
            if not more:
                raise SystemExit
            data += more
        return array.array("I", bytes(data))

    def answer(numbers):
        line.sendall(array.array("I", [0, len(numbers), *numbers]).tobytes())

    *_, size = words(4)
    for _ in range(size):
        line.recv(1)
    answer([1, 0, 1])
    texts = {}
    with open(log, "w", buffering=1) as calls:
        while True:
            _, size = words(2)
            due, batch, at, before, answers, entries = time.time() + SECONDS_A_CALL, words(size), 0, dict(texts), [], []
            while at < len(batch) and batch[at] != NOTES:
                sequence, source, keep, count, _, want = batch[at:at + 6]
                history, new = before.get(source, []), batch[at + 6:at + 6 + count].tolist()
                at += 6 + count
                text = texts[sequence] = history[:keep] + [chosen(kind, history, t - LATER) if t >= LATER else t for t in new]
                sure = len(text) - max(want, 1) + 1
                said = [chosen(kind, text, n) for n in range(len(text) - want + 1, len(text) + 1)]
                right = next((i for i, token in enumerate(text[sure:]) if token != said[i]), len(text) - sure)
                starts = openings(text[:sure])
                answers += said
                entries.append({"question": asked(text), "turn": len(starts), "keep": keep, "fed": count, "guessed": max(want, 1) - 1, "right": right,
                                "sure": sure, "reply": sure - starts[-1] if starts else 0})
            calls.write(json.dumps([time.time(), entries]) + "\n")
            time.sleep(max(0, due - time.time()))
            answer(answers)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (BrokenPipeError, ConnectionResetError):
        # the worker has ended and wants no more answers
        pass
