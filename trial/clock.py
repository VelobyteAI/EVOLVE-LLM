import io, json, time
from array import array

SPECIAL = 151643


def follow(whole, raw, at):
    for size in (3, 2, 1):
        if at + 1 < size:
            continue
        key, end = raw[4 * (at + 1 - size) : 4 * (at + 1)], 4 * at
        while (spot := raw.rfind(key, 0, end)) >= 0:
            if spot % 4 == 0:
                if whole[spot // 4 + size] < SPECIAL:
                    return whole[spot // 4 + size]
                break
            end = spot + 4 * size - 1
    return whole[min(20, at)]


def open(config, limits, budget):
    log, step, copy = io.open(config["log"], "a", buffering=1 << 16), config["step"], config.get("copy", False)
    flying = []

    def answers(sequence, history, tokens, want):
        size = len(history) + len(tokens)
        if not copy or not want:
            return [1000 + ((size - want + i) * 7919 + sequence * 131) % 90000 for i in range(want)]
        whole = history + tokens
        raw = array("I", whole).tobytes()
        return [follow(whole, raw, at) for at in range(size - want, size)]

    def forward(mode, moves, rows):
        start = time.monotonic()
        due = max([start, *flying]) + step
        flying[:] = [due]
        out = [answers(*row[:4]) for row in rows]
        guessed = right = 0
        for (_, _, tokens, want, _), told in zip(rows, out):
            hopes = tokens[len(tokens) - want + 1 :] if want > 1 else []
            guessed += len(hopes)
            for hope, token in zip(hopes, told):
                if hope != token:
                    break
                right += 1
        entry = [start, due, sum(len(r[2]) for r in rows), len(rows)]

        def told():
            if time.monotonic() < due:
                return None
            log.write(json.dumps([*entry, time.monotonic(), guessed, right]) + "\n")
            log.flush()
            return out

        return told

    return forward, 1
