import time
import zlib
MENU = {"temperature": {"form": "number", "state": "same"}, "response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}
SETTINGS = 32000


def open(config, limits, budget):
    def forward(mode, moves, rows):
        if any(want and not settings for *_, want, settings in rows):
            time.sleep(0.004)
        return [[1000 + zlib.crc32(b"%d %d" % (len(history) + len(tokens), n)) % 3000 for n in range(want)] for _, history, tokens, want, _ in rows]

    return forward, 1
