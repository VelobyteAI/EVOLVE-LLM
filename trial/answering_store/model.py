"""A made-up model with a store, for serve.py. Its next token hangs on every token that really lies in the sequence, so a text loaded wrongly gives another reply.
EVENTS gets one line of JSON for each prompt, computed row, save, load and wrong state."""
import json, os, zlib
from array import array

MENU = {"temperature": {"form": "number", "state": "same"}, "response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}
OVER = 151645
# how a prompt of this server ends: <|im_start|>assistant, a line break, an empty think block
CLOSE = [151644, 77091, 198, 151667, 271, 151668, 271]


def prompt_end(text):
    for i in range(len(text) - len(CLOSE), -1, -1):
        if text[i] == CLOSE[0] and text[i : i + len(CLOSE)] == CLOSE:
            return i + len(CLOSE)
    return 0


def next_token(text, value, good):
    q = zlib.crc32(array("I", text).tobytes() + value)
    return OVER if q % 61 == 0 else good[q % len(good)]


def open(config, limits, budget):
    good = json.loads(os.fsdecode(os.read(fd := os.open(config["good"], os.O_RDONLY), 1 << 24)))
    os.close(fd)
    events = os.open(config["events"], os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    state, shelf, lost = {}, {}, config.get("lost", 0)

    def tell(**what):
        os.write(events, (json.dumps(what) + "\n").encode())

    def value_of(settings):
        words, given = list(settings), {}
        while words:
            given[words[0]], words = bytes(words[2 : 2 + words[1]]), words[2 + words[1] :]
        # reply_begins is a place in the text, not a wish of the client's
        return b"|".join(b"%d=%s" % (name, given[name]) for name in sorted(given) if name != 2)

    def forward(mode, moves, rows):
        state.update([(target, state.get(source, [])[:keep]) for source, target, keep in moves])
        out = []
        for name, past, new, want, settings in rows:
            held = state.get(name, [])[: len(past)]
            if held != list(past):
                tell(wrong=name, held=len(held), past=len(past))
            text = state[name] = held + list(new)
            tell(row=name, start=len(past), count=len(new), want=want)
            end = prompt_end(text)
            if end > len(past):
                tell(prompt=text[:end])
            value = value_of(settings)
            out.append([next_token(text[:n], value, good) for n in range(len(text) - want + 1, len(text) + 1)])
        return out

    def carry(source, target, length):
        text = (shelf.get(source, []) if source[0] else state.get(source[1], []))[:length]
        if target[0]:
            shelf[target] = text
            tell(save=length)
        else:
            state[target[1]] = text[: len(text) - lost]
            tell(load=target[1], length=length)

    return forward, 1, [(config["store"], config.get("places", 0), 0)], carry
