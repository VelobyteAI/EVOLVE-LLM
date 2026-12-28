import json
import sys
import threading
from array import array
from os.path import abspath, dirname
from types import SimpleNamespace as Made

import numpy as np

HERE = dirname(abspath(__file__))
sys.path[:0] = [HERE, f"{HERE}/../process", f"{HERE}/../check"]
import engine
import schemas
import serve
from transformers import AutoTokenizer

NEEDS, SECONDS = ("vllm", "tokenizer"), 180
VOCABULARY, LENGTH, PIECE, LONG, OTHERS = 151936, 8192, 256, 4000, 4
OPENS, CLOSES = 151667, 151668
tokenizer = AutoTokenizer.from_pretrained(sys.argv[1])
schemas.cached_tokenizer_from_config = lambda model: tokenizer
own = Made(try_get_generation_config=lambda: {"eos_token_id": [151645, 151643]}, hf_config=Made(model_type="qwen3"))
real = Made(model_config=own, structured_outputs_config=Made(disable_any_whitespace=False), speculative_config=None)
Schemas, made = schemas.Schemas, []


def shaped(_, vocabulary, config, count):
    made.append(Schemas(real, vocabulary, config, count))
    return made[-1]


class Engine(engine.Engine):
    sizes = []

    def launch(self, output, updates, changes, wants, vocabulary, plain, turn, held, masks, *rest):
        for name, size in output.num_scheduled_tokens.items():
            name == "0" and Engine.sizes.append(size)
        super().launch(output, updates, changes, wants, vocabulary, plain, turn, held, masks, *rest)
        self.turn, self.wants = turn, wants
        masks and self.choose(*masks)

    def choose(self, bits, firsts):
        for name, first in firsts.items():
            rows = np.unpackbits(bits[first : first + self.wants[name]].numpy().view(np.uint8), axis=1, bitorder="little")
            self.calls[self.turn][1][name] = [int(np.flatnonzero(row)[-1]) for row in rows]
            self.last[name] = self.calls[self.turn][1][name][-1]
        super().choose(bits, firsts)


schemas.Schemas, engine.Engine = shaped, Engine
forward, _, *stores = engine.open({"file": f"{HERE}/model.py", "blocks": 5 * 2048 + 9, "late": 0, "schemas": True, "thinking_ends": CLOSES}, [OTHERS + 1, LENGTH, VOCABULARY], LENGTH)
menu = list(sys.modules["schemas"].MENU)
places = {name: 5 + at for at, name in enumerate(menu)}


def words(value, begins):
    out = []
    for name, text in (("response_format", value), ("reply_begins", json.dumps({"from": begins}).encode())):
        out += [places[name], len(text), *text]
    return out


def play(prompt, value, compiled_after):
    gate, compile, told = threading.Event(), Schemas.compile, []
    made[0].compile = lambda asked: (gate.wait(60), compile(made[0], asked))[1]

    Engine.sizes = []
    lines = serve.Sequences(forward, (OTHERS + 1, LENGTH, VOCABULARY), LENGTH, lambda raised, answers: told.append((raised, list(answers))), *stores)
    texts = {n: [100 + n] * 5 for n in range(1, OTHERS + 1)}
    keeps, whole, text, keep, failed, settings = dict.fromkeys(texts, 0), False, list(prompt), 0, 0, words(value, len(prompt)) if value else []
    compiled_after or gate.set()
    for step in range(60):
        step == compiled_after and gate.set()
        gate.is_set() and value and made[0].known.get(value) and made[0].known[value][0].exception()
        rows = [(n, keeps[n], texts[n][keeps[n] :], []) for n in texts]
        if value and step > 3 and failed < 2:
            rows.append((0, keep, text[keep:] if whole else text[keep : keep + PIECE], settings))
        lines.step(0, array("I", [word for n, at, tokens, _ in rows for word in (n, n, at, len(tokens), 0, 1, *tokens)] + [serve.FAILED] + [word for *_, given in rows for word in (len(given), *given)]))
        lines.finish()
        raised, answers = told.pop()
        assert not raised
        for (n, at, tokens, _), answer in zip(rows, answers):
            if n:
                keeps[n], texts[n] = len(texts[n]), [*texts[n], answer]
            elif answer == serve.FAILED:
                whole, keep, failed = True, 0, failed + 1
            elif answer == serve.AGAIN:
                whole, keep = True, 0
            else:
                keep = at + len(tokens)
                if keep == len(text):
                    text.append(answer)
    lines.leave()
    made[0].compile = compile.__get__(made[0])
    return {n: text[5:] for n, text in texts.items()}, text[len(prompt) :], list(Engine.sizes), failed


usual, *_ = play([], None, 0)
turns = 0
for prompt in ([7] * LONG, [7] * (LONG - 1) + [OPENS], [7] * (LONG - 2) + [OPENS, CLOSES]):
    replies = []
    for after in (0, 8, 40):
        turns += 1
        form = {"type": "json_schema", "json_schema": {"name": str(turns), "schema": {"type": "object", "properties": {"a": {"enum": ["x", "yy"]}, "b": {"type": "boolean"}}, "required": ["a", "b"], "additionalProperties": False}}}
        others, reply, sizes, failed = play(prompt, json.dumps(form).encode(), after)
        assert not failed and max(sizes) <= PIECE, f"with a schema that is compiled after {after} steps a call takes {max(sizes)} tokens of a prompt"
        assert sum(sizes) < LONG + 100, f"{sum(sizes)} tokens are read for a prompt of {LONG}"
        assert others == usual, "a prompt under a new schema changes the replies beside it"
        replies.append(reply)
    count = min(map(len, replies))
    assert count > 3 and all(reply[:count] == replies[0][:count] for reply in replies), "a reply is another one if its prompt was read beside the compile"
    assert prompt[-1] != CLOSES or all(tokenizer.decode(reply).startswith("{") for reply in replies), "the first token of a reply is not held to its schema"
    assert prompt[-1] != OPENS or not any(tokenizer.decode(reply).startswith("{") for reply in replies), "a thought that the prompt leaves open is held to the schema"
for after in (0, 8, 40):
    turns += 1
    broken = {"type": "json_schema", "json_schema": {"name": str(turns), "schema": {"type": "string", "pattern": "("}}}
    others, _, sizes, failed = play([7] * LONG, json.dumps(broken).encode(), after)
    assert failed == 2 and others == usual and max(sizes, default=0) <= PIECE, "a schema that cannot be used does not fail, or holds up the others"
    assert after == 40 or sum(sizes) < LONG / 2, f"a prompt is read on, {sum(sizes)} tokens of it, though its schema cannot be used"
print(f"ok   a prompt of {LONG} tokens under a new schema is read in pieces of {PIECE}, and the replies beside it stay the same")
