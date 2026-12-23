import os


def open(config, limits, budget):
    state, shelf = {}, {}

    def forward(mode, moves, rows):
        if any(len(history) >= config.get("death", limits[1]) for _, history, *_ in rows):
            os._exit(1)
        state.update({target: state[source][:keep] for source, target, keep in moves})
        for name, past, new, _ in rows:
            state[name] = state.get(name, [])[: len(past)] + new
        return [[hash(tuple(state[name][: len(state[name]) - i])) % limits[2] for i in reversed(range(want))] for name, _, _, want in rows]

    def carry(source, target, length):
        text = (shelf[source] if source[0] else state[source[1]])[:length]
        text = text[: len(text) - config.get("lost", 0)]
        shelf.update({target: text}) if target[0] else state.update({target[1]: text})

    return forward, 1, [(1, config.get("places", 0), 0)], carry
