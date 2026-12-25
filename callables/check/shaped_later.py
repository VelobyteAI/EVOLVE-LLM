import atexit
import builtins
import json
import time

MENU = {"response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}
SETTINGS = 4096
END = 151645
REPLY = [byte - 33 for byte in b'{"ok":true}'] + [END]


def spelled(words):
    given = {}
    while words:
        given[list(MENU)[words[0]]], words = bytes(words[2 : 2 + words[1]]), words[2 + words[1] :]
    return given


class Call:
    def __init__(self, rows, asked, lands):
        self.rows, self.asked, self.lands, self.answers = rows, asked, lands, None
        self.open_end = any(new == [-1] for _, _, new, *_ in rows)


def open(config, limits, budget):
    plant, pause, late = config.get("plant", "none"), config.get("pause", 0.002), config.get("late", 0)
    delayed, lasts, device, seen, before, busy = [], {}, {}, {}, set(), [0]
    count = {"calls": 0, "ahead": 0, "in a row": 0, "outside": 0}

    def free(text):
        value = 2166136261
        for token in text:
            value = (value ^ token) * 16777619 % 2**32
        return (value ^ value >> 15) % 90

    def choose(call):
        call.answers = []
        for (name, past, new, want, _), (verdict, begins) in zip(call.rows, call.asked):
            whole = past + ([device[name]] if new == [-1] else new)
            known = past + ([lasts.get(name, 0)] if new == [-1] else new)
            chosen = []
            for end in range(len(whole) - want + 1, len(whole) + 1):
                reply = known[begins:end] if begins is not None else None
                if reply is None or end < begins:
                    chosen.append(free(whole[:end]))
                elif len(reply) < len(REPLY) and reply == REPLY[: len(reply)]:
                    chosen.append(REPLY[len(reply)])
                else:
                    count["outside"] += 1
                    chosen.append(free(whole[:end]))
            if chosen:
                device[name] = chosen[-1]
            call.answers.append(verdict if want and verdict is not None else chosen)

    def decide():
        while delayed:
            choose(delayed.pop())

    def asks(settings, want):
        given = spelled(settings)
        value = given.get("response_format")
        if value is None or json.loads(value)["type"] == "text":
            return None, None
        if want and seen.setdefault(value, 0) < late:
            seen[value] += 1
            return False, None
        return None, json.loads(given["reply_begins"])["from"]

    def forward(mode, moves, rows):
        decide()
        rows = [(name, list(past), list(new), want, settings) for name, past, new, want, settings in rows]
        call = Call(rows, [asks(settings, want) for *_, want, settings in rows], max(time.monotonic(), busy[0]) + pause)
        busy[0] = call.lands
        ahead = {name for name, _, new, *_ in rows if new == [-1]}
        count["calls"] += 1
        count["ahead"] += len(ahead)
        count["in a row"] += len(ahead & before)
        before.clear()
        before.update(ahead)
        delayed.append(call) if call.open_end else choose(call)

        def read():
            if plant == "every call" or plant == "open calls" and call.open_end or delayed and delayed[-1] is call:
                decide()
            if time.monotonic() < call.lands:
                return None
            lasts.update((name, answer[-1]) for (name, *_), answer in zip(call.rows, call.answers) if answer)
            return call.answers

        return read

    def tell():
        with builtins.open(config["count"], "w") as file:
            json.dump(count, file)

    atexit.register(tell)
    return forward, 1
