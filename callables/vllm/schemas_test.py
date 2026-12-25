import contextlib
import io
import json
import random
import re
import sys
import time
from os.path import dirname
from types import SimpleNamespace as Made

import torch
from transformers import AutoTokenizer

sys.path.insert(0, dirname(__file__))
import schemas
from zod import PAIRS

tokenizer = AutoTokenizer.from_pretrained(sys.argv[1])
VOCABULARY, dice = 151936, random.Random(3)
schemas.cached_tokenizer_from_config = lambda model: tokenizer
model = Made(try_get_generation_config=lambda: {"eos_token_id": [151645, 151643]}, hf_config=Made(model_type="qwen3"))
settings = Made(model_config=model, structured_outputs_config=Made(disable_any_whitespace=False), speculative_config=None)
FORM = {"type": "object", "properties": {"name": {"enum": ["ann", "bob"]}, "age": {"type": "integer", "minimum": 0, "maximum": 99}, "tags": {"type": "array", "items": {"enum": ["a", "b"]}, "maxItems": 2}},
        "required": ["name", "age", "tags"], "additionalProperties": False}
VALUE = json.dumps({"type": "json_schema", "json_schema": {"name": "x", "strict": True, "schema": FORM}}).encode()


def ready(made, value, begins, prompt=()):
    while (begun := made.begin({"response_format": value, "reply_begins": json.dumps({"from": begins}).encode()}, list(prompt) or [0] * begins, [])) is False:
        time.sleep(0.01)
    return begun


def allowed(bits, row):
    words = bits[row].numpy().astype("uint32")
    return [n for n in range(VOCABULARY) if words[n >> 5] >> (n & 31) & 1]


def write(made, sequence, start, prompt, before=(), value=VALUE, whole=json.loads):
    begun, text = ready(made, value, start, prompt), [*prompt, *before]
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
            assert set(choices) <= set(made.ends) or whole(tokenizer.decode(text[len(prompt) + len(before) : -1]))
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
OPENS, CLOSES, TURN = 151667, 151668, 151645
bits, _ = thinking.mask([(1, ready(thinking, VALUE, 2, [1, OPENS]), 0, [1, OPENS, 7, 8, CLOSES], 4)])
assert all((bits[n] == -1).all() for n in range(3)) and not (bits[3] == -1).all(), "the thinking is bound"
write(thinking, 5, 2, [1, OPENS], [7, 8, CLOSES])
for prompt in ([1, OPENS, 7, CLOSES, 7], [1, OPENS, CLOSES], [OPENS, 7, CLOSES, 1, TURN, 3, OPENS, CLOSES]):
    begun = ready(thinking, VALUE, len(prompt), prompt)
    bits, firsts = thinking.mask([(6, begun, len(prompt), [], 1)])
    first = allowed(bits, firsts[6])
    assert len(first) < 1000 and OPENS not in first, "a prompt that closes the thinking leaves the reply free"
    assert begun == thinking.begin({"response_format": VALUE, "reply_begins": json.dumps({"from": len(prompt)}).encode()}, prompt[:1], prompt[1:]), "the place where a call is cut counts"
    write(thinking, 7, len(prompt), prompt)
long = [1, 2, OPENS, 7, CLOSES, 5]
for end in range(1, len(long)):
    assert thinking.begin({"response_format": VALUE, "reply_begins": json.dumps({"from": len(long)}).encode()}, long[: end - 1], long[end - 1 : end]) is not schemas.UNUSABLE, "a piece of a prompt makes its schema fail"
assert thinking.begin({"response_format": VALUE, "reply_begins": json.dumps({"from": len(long)}).encode()}, long[:4], long[4:])[3] is False, "the last piece of a prompt does not decide"
for prompt in ([1, 2], [1, OPENS, 7, CLOSES, 5, TURN, 3]):
    begun = ready(thinking, VALUE, len(prompt), prompt)
    bits, firsts = thinking.mask([(8, begun, len(prompt), [], 1)])
    first = allowed(bits, firsts[8])
    assert len(first) < 1000 and OPENS in first, "without a sign in the prompt the reply starts with a thought or with the schema"
    bits, _ = thinking.mask([(9, begun, len(prompt), [OPENS, 7, CLOSES], 4)])
    assert allowed(bits, 0) == first and all((bits[n] == -1).all() for n in (1, 2)) and len(allowed(bits, 3)) < 1000, "a thought that the reply opens is bound, or what follows it is not"
    write(thinking, 10, len(prompt), prompt, [OPENS, 7, CLOSES])
    brace = next(n for n in first if tokenizer.decode([n]) == "{")
    bits, _ = thinking.mask([(11, begun, len(prompt), [brace], 1)])
    assert len(allowed(bits, 0)) < 1000, "a reply without a thought is left free"
assert made.begin({"response_format": b'{"type": "text"}', "reply_begins": b'{"from": 1}'}, [0], []) in (False, None)
for bad in (b"{", b'{"type": "a type nobody knows"}', b'{"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "string", "pattern": "("}}}', b'{"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "array", "contains": {"type": "null"}, "uniqueItems": true}}}'):
    assert ready(made, bad, 1) is schemas.UNUSABLE, bad
TOOLS = {"weather": {"city": {"enum": ["Rome", "Oslo"]}}, "add": {"a": {"type": "integer", "minimum": 0, "maximum": 99}, "b": {"type": "integer", "minimum": 0, "maximum": 99}}}


def tag(*names):
    return [{"type": "tag", "begin": f'<tool_call>\n{{"name": "{name}", "arguments": ', "end": "}\n</tool_call>",
             "content": {"type": "json_schema", "json_schema": {"type": "object", "properties": TOOLS[name], "required": list(TOOLS[name]), "additionalProperties": False}}} for name in names]


def rule(form):
    return json.dumps({"type": "structural_tag", "format": form}).encode()


def calls(text):
    found = []
    while text:
        head, _, rest = text.partition("<tool_call>\n")
        body, end, text = rest.partition("\n</tool_call>")
        assert not head.strip() and end, f"something besides calls: {text!r}"
        found.append(json.loads(body))
        assert set(found[-1]) == {"name", "arguments"} and set(found[-1]["arguments"]) == set(TOOLS[found[-1]["name"]]), found[-1]
    return found


def follows(value, text):
    begun, tokens = ready(made, value, 0), [*tokenizer.encode(text), made.ends[0]]
    bits, _ = made.mask([(9999, begun, 0, tokens[:-1], len(tokens) - 1)])
    first, _ = made.mask([(9998, begun, 0, [], 1)])
    return all(int(row[token >> 5]) >> (token & 31) & 1 for row, token in zip([*first, *bits], tokens))


CALLS = ['<tool_call>\n{"name": "weather", "arguments": {"city": "Rome"}}\n</tool_call>', '<tool_call>\n{"name": "add", "arguments": {"a": 3, "b": 40}}\n</tool_call>']
required = {"type": "tags_with_separator", "tags": tag("weather", "add"), "separator": "\n", "at_least_one": True, "stop_after_first": False}
FORMS = {"required": (rule(required), (1, 1, 1, 0, 0)), "one call only": (rule({**required, "stop_after_first": True}), (1, 1, 0, 0, 0)),
         "a named function": (rule({**required, "tags": tag("add"), "stop_after_first": True}), (0, 1, 0, 0, 0)),
         "text or one call": (rule({"type": "triggered_tags", "triggers": ["<tool_call>"], "tags": tag("weather", "add"), "at_least_one": False, "stop_after_first": True}), (1, 1, 0, 1, 1))}
for name, (value, wanted) in FORMS.items():
    texts = (CALLS[0], CALLS[1], "\n".join(CALLS), "Hello, how are you?", "Let me look.\n" + CALLS[0])
    got = tuple(int(follows(value, text)) for text in texts)
    assert got == wanted, f"{name}: {got} and not {wanted}"
    for turn in range(6 if wanted[3] == 0 else 0):
        found = calls(tokenizer.decode(write(made, 5000 + 10 * turn, 2, [1, 2], value=value, whole=calls)))
        assert found and (name == "required" or len(found) == 1) and (name != "a named function" or found[0]["name"] == "add"), found
    print(f"ok   {name}: replies are calls as they should be")
for bad in ({"type": "tags_with_separator", "tags": [], "separator": "", "at_least_one": True}, {"type": "nothing"}, {**required, "tags": [{**tag("add")[0], "content": {"type": "json_schema", "json_schema": {"type": "string", "pattern": "("}}}]}):
    assert ready(made, rule(bad), 1) is schemas.UNUSABLE, bad
for odd in ({"type": "array", "items": {"type": "integer"}, "uniqueItems": True}, {"type": "string", "format": "a format nobody knows"}, {"type": "number", "multipleOf": 3}):
    inner = {"type": "object", "properties": {"a": {"anyOf": [{"type": "null"}, odd]}}, "required": ["a"]}
    content = {"type": "json_schema", "json_schema": inner}
    deep = {**required, "tags": [tag("add")[0], {**tag("weather")[0], "content": {"type": "sequence", "elements": [{"type": "const_string", "value": " "}, content]}}]}
    old = json.dumps({"type": "structural_tag", "structures": [{"begin": "<a>", "schema": inner, "end": "</a>"}], "triggers": ["<a>"]}).encode()
    for value in (rule({**required, "tags": [{**tag("add")[0], "content": content}]}), rule(deep), old, rule({"type": "dispatch", "rules": [["<a>", content]]})):
        assert ready(made, value, 1) is schemas.UNUSABLE, f"a keyword that binds nothing is passed over: {value}"
    inner["properties"]["a"] = {"type": "null"}
    assert ready(made, rule(deep), 1) is not schemas.UNUSABLE, "a tag without such a keyword is refused"
errors = io.StringIO()
with contextlib.redirect_stderr(errors):
    served = {"type": "object", "properties": {"MINE": {"type": "string", "maxLength": 3, "MINE": 1}}, "not": {"required": ["MINE"]}, "if": {}}
    values = [json.dumps({"type": "json_schema", "json_schema": {"name": "MINE", "schema": served}}).encode(), rule({**tag("add")[0], "content": {"type": "json_schema", "json_schema": served}})]
    for value in values * 3:
        assert ready(made, value, 1) not in (None, schemas.UNUSABLE), "a schema that was served until now is refused"
lines = [line for line in errors.getvalue().splitlines() if line.startswith("a schema is served")]
assert len(lines) == 2 and "MINE" not in errors.getvalue() and all("if" in line and "not" in line and "an unknown keyword" in line for line in lines), errors.getvalue()


def keeps(schema, text):
    begun = ready(made, json.dumps({"type": "json_schema", "json_schema": {"name": "x", "schema": schema}}).encode(), 0)
    assert begun is not schemas.UNUSABLE, schema
    tokens = [*tokenizer.encode(json.dumps(text)), made.ends[0]]
    bits, _ = made.mask([(9999, begun, 0, tokens[:-1], len(tokens) - 1)])
    first, _ = made.mask([(9998, begun, 0, [], 1)])
    return all(int(row[token >> 5]) >> (token & 31) & 1 for row, token in zip([*first, *bits], tokens))


TEXTS = {
    "email": ["a.b@c.co", "a@b.c.com", "a@b", "a"],
    "date": ["2020-02-29", "2021-02-28", "2021-02-29", "2020-02-30", "2020-1-1"],
    "ipv4": ["1.2.3.4", "255.0.0.1", "01.2.3.4", "999.1.1.1"],
    "ipv6": ["1:2:3:4:5:6:7:8", "::1", "1::", "::", "1::2:3:4:5", "::ffff:1.2.3.4", "1:2"],
    "uuid": [*(f"123e4567-e89b-{version}2d3-a456-426614174000" for version in range(10)), "00000000-0000-0000-0000-000000000000", "123e4567-e89b-12d3-c456-426614174000"],
    "date-time": [f"{day}T10:20:30{fraction}{zone}" for day in ("2020-02-29", "2020-02-30") for fraction in ("", *("." + "7" * digits for digits in range(1, 11))) for zone in ("Z", "+01:00", "")],
}
for form, pattern, right, wrong in [
    *((form, pattern, *([text for text in TEXTS[form] if bool(re.search(pattern, text)) == fits] for fits in (True, False))) for form, pattern in sorted(PAIRS)),
    ("date", r"^\d{4}-\d{2}-\d{2}$", ["2020-01-31"], ["2020-99-99"]),
    ("ipv4", r"^\d+\.\d+\.\d+\.\d+$", ["1.2.3.4"], ["999.1.1.1"]),
    ("email", "^.+@.+$", ["a@b.co"], ["a b@!"]),
    ("date", ".+", ["2020-01-31"], ["x", "2020-13-01"]),
    ("starts_with", "^ab.*", ["abc"], ["xabc"]),
]:
    both = {"type": "object", "properties": {"a": {"type": "string", "format": form, "pattern": pattern}}, "required": ["a"]}
    assert right and wrong and all(keeps(both, {"a": text}) for text in right) and not any(keeps(both, {"a": text}) for text in wrong), f"{form} and its pattern do not hold together"
begun, times = ready(made, VALUE, 0), []
for n in range(200):
    began = time.perf_counter()
    made.mask([(100 + s, begun, 0, [], 1) for s in range(16)])
    times.append(time.perf_counter() - began)
print(f"16 masks take {1e6 * sorted(times)[100]:.0f} us")
print("ok   replies follow their schema, and what cannot be used is refused")
