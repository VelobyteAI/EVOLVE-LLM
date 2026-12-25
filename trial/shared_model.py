"""A made-up model whose replies are handed over in files, and which keeps its texts in one tight memory if it's told to."""
import json, zlib
from array import array
from pathlib import Path

from blocks import Blocks

MENU = {"temperature": {"form": "number", "state": "same"}, "response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}
SETTINGS = 16384
MARK, HEAD, END, SHARP, OPENS, CLOSES = 151644, 77091, 151645, 2, 151657, 151658
ASKED = [23, 23, 23, 23, 198]
SIZE = 16


def told(settings, name):
    while settings:
        place, size = settings[:2]
        if list(MENU)[place] == name:
            return bytes(settings[2 : 2 + size])
        settings = settings[2 + size :]


def masks(path, vocabulary):
    """The vLLM callable's own schemas.py, without a card: which tokens may come under a schema."""
    import sys
    from types import SimpleNamespace as Made

    import numpy as np
    from transformers import AutoTokenizer

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "callables/vllm"))
    import schemas

    words = AutoTokenizer.from_pretrained(path)
    schemas.cached_tokenizer_from_config = lambda model: words
    model = Made(try_get_generation_config=lambda: {"eos_token_id": [151645, 151643]}, hf_config=Made(model_type="qwen3"))
    made = schemas.Schemas(Made(model_config=model, structured_outputs_config=Made(disable_any_whitespace=False), speculative_config=None), vocabulary, {})
    blank = np.array([n for n in range(151643) if not words.decode([n]).strip()])

    def pick(name, history, tokens, settings, anew):
        given = {"response_format": told(settings, "response_format"), "reply_begins": told(settings, "reply_begins")}
        begun = made.begin(given)
        if begun is False:
            return False
        if begun is schemas.UNUSABLE:
            return None
        if anew:
            begun = (*begun[:2], len(history) + len(tokens))
        start = min(begun[2], len(history))
        bits, firsts = made.mask([(name, begun, start, (history + tokens)[start:], 1)])
        free = np.unpackbits(bits[firsts[name]].numpy().view(np.uint8), bitorder="little")[:vocabulary].astype(bool)
        some = free.copy()
        some[blank] = False
        choices = np.flatnonzero(some if some.any() else free)
        return int(choices[zlib.crc32(array("I", history + tokens).tobytes()) % len(choices)])

    return pick


def open(config, limits, budget):
    pick = masks(config["masked"], limits[2]) if config.get("masked") else None
    whole, off, scripts, log = config.get("whole", 0), config.get("damaged"), Path(config["scripts"]), Path(config["log"])
    card, cells, last, texts, known = Blocks(range(whole // SIZE), SIZE), {}, {}, {}, {}
    seen = dict.fromkeys(("calls", "rows", "given back", "resumed", "resumed inside a call", "resumed inside JSON"), 0)

    def begins(text):
        """Where the reply begins, and which script it follows."""
        for i in range(len(text) - 1, 0, -1):
            if text[i] == HEAD and text[i - 1] == MARK:
                start, ends = i + 6, END
                break
            if text[i] == SHARP and 15 <= text[i - 1] <= 24:
                start, ends = i + 1, SHARP
                break
        else:
            return None, None
        at = start - 1
        while at >= 0 and text[at : at + len(ASKED)] != ASKED:
            at -= 1
        if at < 0:
            return start, None
        number = 0
        for x in text[at + len(ASKED) :]:
            if x == ends:
                return start, number
            if not 15 <= x <= 24:
                return start, None
            number = 10 * number + x - 15
        return start, None

    def choice(text):
        start, which = begins(text)
        if start is None or len(text) < start:
            return 1000
        k = len(text) - start
        if which is not None:
            if which not in known:
                known[which] = json.loads((scripts / str(which)).read_text())
            return known[which][k] if k < len(known[which]) else END
        q = zlib.crc32(array("I", text[:start]).tobytes())
        return END if k >= 20 + q % 60 else 1000 + zlib.crc32(array("I", [q, k]).tobytes()) % 3000

    def spots(name, end):
        return [(block, n) for block in card.held.get(name, []) for n in range(SIZE)][:end]

    def hold(asked):
        seen["given back"] += sum(length == 0 for *_, length in asked)
        for old, new in card.arrange(asked):
            cells.update({(new, n): cells.get((old, n)) for n in range(SIZE)})

    def text_of(name, history, tokens):
        if not whole:
            mine = texts.get(name, [])
            texts[name] = text = [mine[i] if x < 0 else x for i, x in enumerate(history)] + list(tokens)
            return text
        end = len(history) + len(tokens)
        tokens = [last[name]] if tokens == [-1] else tokens
        places = spots(name, end)
        cells.update(zip(places[len(history) :], tokens))
        return [cells.get(place) for place in places]

    def forward(mode, moves, rows):
        old = dict(texts)
        for source, target, keep in moves:
            texts[target] = old.get(source, [])[:keep]
        out = []
        seen["calls"] += 1
        seen["rows"] += len(rows)
        for name, history, tokens, want, settings in rows:
            text = text_of(name, history, tokens)
            answers = [choice(text[:n]) for n in range(len(text) - want + 1, len(text) + 1)]
            start, _ = begins(text)
            shaped = pick and want and told(settings, "response_format")
            if shaped:
                assert want == 1
                anew = off == "anew" and not history and start is not None and len(text) > start
                one = pick(name, text[: len(history)], text[len(history) :], settings, anew)
                answers = one if one is None or one is False else [one]
            if not history and start is not None and len(text) > start:
                said = text[start:]
                seen["resumed"] += 1
                seen["resumed inside a call"] += said.count(OPENS) > said.count(CLOSES)
                seen["resumed inside JSON"] += b"json" in bytes(x for x in settings if x < 256)
                if off and off != "anew":
                    answers = [1000 for _ in answers]
            last[name] = answers[-1] if answers else None
            out.append(answers)
        if seen["calls"] % 20 == 0:
            log.write_text(json.dumps(seen))
        return out

    if whole:
        return forward, 1, [], None, (whole, SIZE, limits[0], hold)
    return forward, 1
