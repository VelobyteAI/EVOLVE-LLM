import os
from itertools import count
from random import Random


class Work:
    def __init__(self, number, wait, results):
        self.number, self.wait, self.results = number, wait, results


def open(config, limits, budget):
    state, last, flying, numbers, dice = {}, {}, [], count(1), Random(7)
    late, trouble, death = config.get("late", 6), config.get("trouble", 0), config.get("death", 0)

    def run(rows):
        results = []
        for name, past, new, want, _ in rows:
            wrong = past != state.get(name, [])[: len(past)]
            text = state[name] = past + ([last[name]] if new == [-1] else new)
            chosen = [hash(tuple(text[: end + 1])) % limits[2] for end in range(len(text) - want, len(text))]
            last[name] = chosen[-1] if want else None
            results.append(None if wrong else chosen)
        return results

    def forward(mode, moves, rows):
        number = next(numbers)
        if number == death:
            os._exit(1)
        state.update([(target, state[source][:keep]) for source, target, keep in moves])
        work = Work(number, dice.randrange(late + 1), run([(name, list(past), *rest) for name, past, *rest in rows]))
        flying.append(work)

        def read():
            if work.wait:
                for other in flying:
                    other.wait -= other.wait > 0
                return None
            flying.remove(work)
            if trouble and number % trouble == 0:
                raise RuntimeError("trouble in one of several calls")
            if config.get("swap") and flying and list(map(len, flying[0].results)) == list(map(len, work.results)):
                flying[0].results, work.results = work.results, flying[0].results
            return work.results

        read.ready = lambda: not work.wait
        return read

    return forward, 1
