import os


def open(config, limits, budget):
    def answer(history):
        return hash(tuple(history)) % limits[2]

    def forward(mode, moves, rows):
        if any(len(history) >= config.get("death", limits[1]) for _, history, *_ in rows):
            os._exit(1)
        return [[answer(past + new[: i + 1]) for i in range(len(new) - want, len(new))] for _, past, new, want in rows]

    return forward, 1
