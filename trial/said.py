import io
import json


def open(config, limits, budget):
    log = config["log"]

    def forward(mode, moves, rows):
        with io.open(log, "a") as f:
            for _, history, tokens, want, _ in rows:
                f.write(json.dumps([list(history), list(tokens), want]) + "\n")
        return [[151645] * want for _, _, _, want, _ in rows]

    return forward, 1
