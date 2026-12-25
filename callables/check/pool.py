import os
from itertools import count

from blocks import Blocks


def open(config, limits, budget):
    size, most, trouble = config["step"], config.get("rows", limits[0]), config.get("trouble", 0)
    early = config.get("early", 0)
    card, host = Blocks(range(config["whole"] // size), size), Blocks(range(config.get("blocks", 0)), size)
    cells, kept, last, calls, steps, death = {}, {}, {}, count(1), count(1), config.get("death", 0)

    def spots(pool, name, end):
        return [(block, n) for block in pool.held.get(name, []) for n in range(size)][:end]

    def hold(texts):
        if early and sum(length > 0 for *_, length in texts) > 1 and next(calls) % early == 0:
            raise RuntimeError("trouble before the memory is arranged")
        for old, new in card.arrange(texts):
            cells.update({(new, n): cells.get((old, n)) for n in range(size)})

    def carry(source, target, length):
        if target[0] and source[0]:
            host.share(source, target, length)
        elif target[0]:
            if host.take(target, length) is None:
                return False
            kept.update(zip(spots(host, target, length), map(cells.get, spots(card, source[1], length))))
        else:
            cells.update(zip(spots(card, target[1], length), map(kept.get, spots(host, source, length))))

    def forward(mode, moves, rows):
        if moves or len(rows) > most:
            raise ValueError("a pool gets no moves and no more rows than it has")
        if death and next(steps) % death == 0:
            os._exit(1)
        if trouble and len(rows) > 1 and next(calls) % trouble == 0:
            raise RuntimeError("trouble with several rows")
        for name, history, tokens, *_ in rows:
            tokens = [last[name]] if tokens == [-1] else tokens
            cells.update(zip(spots(card, name, len(history) + len(tokens))[len(history) :], tokens))
        results = []
        for name, history, tokens, want, _ in rows:
            text = [cells.get(spot) for spot in spots(card, name, len(history) + len(tokens))]
            results.append([hash(tuple(text[: end + 1])) % limits[2] for end in range(len(text) - want, len(text))])
            last[name] = results[-1][-1] if want else None
        waits = [None] * config.get("late", 0)
        return (lambda: waits.pop() if waits else results) if waits else results

    return forward, 1, [(config["store"], config.get("places", 0), 0)], carry, (config["whole"], size, most, hold)
