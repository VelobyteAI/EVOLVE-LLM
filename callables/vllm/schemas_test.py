import contextlib
import io
import json
import random
import sys
import time
from os.path import dirname
from types import SimpleNamespace as Made

import torch
from transformers import AutoTokenizer

sys.path[:0] = [dirname(__file__), f"{dirname(__file__) or '.'}/../process"]
import schemas

tokenizer = AutoTokenizer.from_pretrained(sys.argv[1])
VOCABULARY, dice = 151936, random.Random(3)
schemas.cached_tokenizer_from_config = lambda model: tokenizer
model = Made(try_get_generation_config=lambda: {"eos_token_id": [151645, 151643]}, hf_config=Made(model_type="qwen3"))
settings = Made(model_config=model, structured_outputs_config=Made(disable_any_whitespace=False), speculative_config=None)
FORM = {"type": "object", "properties": {"name": {"enum": ["ann", "bob"]}, "age": {"type": "integer", "minimum": 0, "maximum": 99}, "tags": {"type": "array", "items": {"enum": ["a", "b"]}, "maxItems": 2}},
        "required": ["name", "age", "tags"], "additionalProperties": False}
VALUE = json.dumps({"type": "json_schema", "json_schema": {"name": "x", "strict": True, "schema": FORM}}).encode()


def ready(made, value, begins):
    while (begun := made.begin({"response_format": value, "reply_begins": json.dumps({"from": begins}).encode()})) is False:
        time.sleep(0.01)
    return begun


def allowed(bits, row):
    words = bits[row].numpy().astype("uint32")
    return [n for n in range(VOCABULARY) if words[n >> 5] >> (n & 31) & 1]


def write(made, sequence, start, prompt, before=()):
    begun, text = ready(made, VALUE, start), [*prompt, *before]
    while True:
        base = dice.randrange(start + 1)
        bits, firsts = made.mask([(sequence, begun, base, text[base:], 1)])
        choices = allowed(bits, firsts[sequence])
        short = [n for n in choices if len(tokenizer.decode([n]).strip()) > 0] or choices
        token = dice.choice(short)
        if dice.random() < 0.3:
            guesses = [token, dice.randrange(1000), dice.randrange(1000)]
            many, first = made.mask([(sequence, begun, base, text[base:] + guesses, 4)])
            assert torch.equal(many[first[sequence]], bits[firsts[sequence]]), "a guess changes the mask before it"
        if dice.random() < 0.2:
            sequence += 1
        text.append(token)
        if token in made.ends:
            assert set(choices) <= set(made.ends) or json.loads(tokenizer.decode(text[len(prompt) + len(before) : -1]))
            return text[len(prompt) + len(before) : -1]


made = schemas.Schemas(settings, VOCABULARY, {})
for turn in range(12):
    prompt = [dice.randrange(1000) for _ in range(dice.randrange(1, 30))]
    reply = json.loads(tokenizer.decode(write(made, 10 * turn, len(prompt), prompt)))
    assert set(reply) == {"name", "age", "tags"} and reply["name"] in ("ann", "bob") and 0 <= reply["age"] <= 99 and set(reply["tags"]) <= {"a", "b"}, reply
begun = ready(made, VALUE, 5)
bits, _ = made.mask([(1, begun, 0, [1, 2, 3, 4, 5], 5)])
assert all((bits[n] == -1).all() for n in range(4)) and not (bits[4] == -1).all(), "the mask begins at the wrong place"
thinking = schemas.Schemas(settings, VOCABULARY, {"thinking_ends": 151668})
bits, _ = thinking.mask([(1, ready(thinking, VALUE, 2), 0, [1, 2, 7, 8, 151668], 4)])
assert all((bits[n] == -1).all() for n in range(3)) and not (bits[3] == -1).all(), "the thinking is bound"
write(thinking, 5, 2, [1, 2], [7, 8, 151668])
assert made.begin({"response_format": b'{"type": "text"}', "reply_begins": b'{"from": 1}'}) in (False, None)
for bad in (b"{", b'{"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "string", "pattern": "("}}}', b'{"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "array", "contains": {"type": "null"}, "uniqueItems": true}}}'):
    assert ready(made, bad, 1) is schemas.UNUSABLE, bad
errors = io.StringIO()
with contextlib.redirect_stderr(errors):
    for bad in ({"type": "string", "pattern": "MINE("}, {"$ref": "#/$defs/MINE"}, {"type": "MINE"}, {"type": "string", "format": "MINE"}):
        assert ready(made, json.dumps({"type": "json_schema", "json_schema": {"name": "MINE", "schema": bad}}).encode(), 1) is schemas.UNUSABLE, bad
    assert ready(made, b'{"MINE', 1) is schemas.UNUSABLE
lines = [line for line in errors.getvalue().splitlines() if line.startswith("a schema is refused: ")]
assert len(lines) == 5 and "MINE" not in errors.getvalue(), errors.getvalue()
begun, times = ready(made, VALUE, 0), []
for n in range(200):
    began = time.perf_counter()
    made.mask([(100 + s, begun, 0, [], 1) for s in range(16)])
    times.append(time.perf_counter() - began)
print(f"16 masks take {1e6 * sorted(times)[100]:.0f} us")
print("ok   replies follow their schema, and what cannot be used is refused")
