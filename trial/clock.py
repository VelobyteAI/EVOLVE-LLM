import io, json, time


def open(config, limits, budget):
    log, step = io.open(config["log"], "a", buffering=1 << 16), config["step"]
    flying = []

    def forward(mode, moves, rows):
        start = time.monotonic()
        due = max([start, *flying]) + step
        flying[:] = [due]
        out = [[1000 + (len(history) * 7 + sequence * 131) % 3000] * want for sequence, history, _, want, _ in rows]
        entry = [start, due, sum(len(r[2]) for r in rows), len(rows)]

        def told():
            if time.monotonic() < due:
                return None
            log.write(json.dumps([*entry, time.monotonic(), sum(max(0, r[3] - 1) for r in rows)]) + "\n")
            log.flush()
            return out

        return told

    return forward, 1
