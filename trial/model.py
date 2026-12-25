import json
from pathlib import Path
MENU = {"temperature": {"form": "number", "state": "same"}, "response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}


def open(config, limits, budget):
    log = Path(config["log"])

    def forward(mode, moves, rows):
        out = []
        for s, history, tokens, want, settings in rows:
            words, given = list(settings), {}
            while words:
                given[words[0]] = bytes(words[2 : 2 + words[1]]).decode()
                words = words[2 + words[1] :]
            if want and 1 in given:
                with log.open("a") as f:
                    f.write(json.dumps([given[1], given.get(2)]) + "\n")
            n = len(history) + len(tokens)
            out.append([config["end"] if n % 5 == 0 else 1000 + n % 50 for n in range(n - want + 1, n + 1)])
        return out

    return forward, 1
