import atexit
import os


def open(config, limits, budget):
    held, last, late, fail, seen = {}, {}, config.get("late", 0), config.get("fail"), []

    def answer(history):
        return hash(tuple(history)) % limits[2]

    def run(moves, rows):
        held.update([(target, held[source][:keep]) for source, target, keep in moves])
        results = []
        for name, history, new, want in rows:
            if history != held.get(name, [])[: len(history)]:
                os._exit(1)
            text = history + ([last[name]] if new == [-1] else new)
            chosen = [answer(text[: end + 1]) for end in range(len(text) - want, len(text))]
            held[name], last[name] = text, chosen[0 if config.get("stale") else -1] if want else None
            results.append(None if fail and any(token % fail == 0 for token in chosen) else chosen)
        return results

    def forward(mode, moves, rows):
        if any(len(history) >= config.get("death", limits[1]) for _, history, *_ in rows):
            os._exit(1)
        seen.extend(new for _, _, new, _ in rows if new == [-1])
        work, waits = [(name, list(history), new, want) for name, history, new, want in rows], [None] * late
        return (lambda: waits.pop() if waits else run(moves, work)) if late else run(moves, work)

    atexit.register(lambda: print(len(seen), "open tokens", flush=True))
    return forward, 1
