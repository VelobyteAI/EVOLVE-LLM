import atexit
import ctypes
import os

from blocks import Blocks

MENU = {"seed": {"form": "number", "state": "same"}}


def open(config, limits, budget):
    passes = []
    state, shelf, last, late, fail, seen = {}, {}, {}, config.get("late", 0), config.get("fail"), []
    again = [None] * config.get("again", 0)
    flying = []

    def run(moves, rows):
        state.update([(target, state[source][:keep]) for source, target, keep in moves])
        results = []
        for name, past, new, want, settings in rows:
            wrong = past != state.get(name, [])[: len(past)]
            text = state[name] = past + ([last[name]] if new == [-1] else new)
            chosen = [hash((*text[: end + 1], *(settings if not config.get("deaf") else ()))) % limits[2] for end in range(len(text) - want, len(text))]
            last[name] = chosen[0 if config.get("stale") else -1] if want else None
            early = want and settings and again and not again.pop()
            results.append(None if wrong or (fail and any(token % fail == 0 for token in chosen)) else False if early else chosen)
        return results

    def forward(mode, moves, rows):
        if any(len(history) >= config.get("death", limits[1]) for _, history, *_ in rows):
            os._exit(1)
        passes.append(len(rows))
        ahead, stuck = any(new == [-1] for _, _, new, *_ in rows), config.get("stuck", "")
        if os.path.exists(stuck) and (ahead or not late):
            os.unlink(stuck)
            ctypes.PyDLL(None).pause()
        if len(passes) == config.get("hang"):
            ctypes.PyDLL(None).pause()
        seen.extend(new for _, _, new, *_ in rows if new == [-1])
        work, waits = [(name, list(history), *row) for name, history, *row in rows], [None] * late
        if not late:
            return run(moves, work)
        if len(flying) > 1:
            print("a third call at once", flush=True)
            os._exit(1)
        flying.append(work)

        def read():
            if waits:
                return waits.pop()
            flying.pop(0)
            return run(moves, work)

        return read

    def carry(source, target, length):
        text = (shelf[source] if source[0] else state[source[1]])[:length]
        text = text[: len(text) - config.get("lost", 0)]
        shelf.update({target: text}) if target[0] else state.update({target[1]: text})

    host, content = Blocks(range(config.get("blocks", 0)), 4), {}

    def packed(source, target, length):
        if target[0] and source[0]:
            host.share(source, target, length)
        elif target[0]:
            blocks = host.take(target, length)
            if blocks is None:
                return False
            content.update((block, state[source[1]][4 * n : 4 * n + 4]) for n, block in enumerate(blocks))
        else:
            state[target[1]] = [token for block in host.held[source] for token in content[block]][:length]

    atexit.register(lambda: print(len(seen), "open tokens", flush=True))
    return forward, 1, [(config["store"], config.get("places", 0), 0)], packed if "blocks" in config else carry
