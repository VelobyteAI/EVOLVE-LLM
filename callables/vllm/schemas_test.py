import contextlib
import io
import json
import random
import re
import re._parser as sre
import sys
import time
from os.path import dirname
from types import SimpleNamespace as Made

import numpy as np
import torch
from transformers import AutoTokenizer

sys.path[:0] = [dirname(__file__), f"{dirname(__file__) or '.'}/../process"]
import schemas
from patterns import INSTEAD, SPANS
from spans import spans
from vllm.v1.structured_output.backend_xgrammar import STRING_SUPPORTED_FORMATS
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
    while (begun := made.begin(0, {"response_format": value, "reply_begins": json.dumps({"from": begins}).encode()}, list(prompt) or [0] * begins, [])) is False:
        time.sleep(0.01)
    return begun


def masks(made, rows):
    while True:
        bits, firsts, late = made.mask(rows)
        if not late:
            return bits, firsts
        assert set(late.values()) == {False}, late


def allowed(bits, row):
    return np.flatnonzero(np.unpackbits(bits[row].numpy().view(np.uint8), bitorder="little")[:VOCABULARY]).tolist()


def write(made, sequence, start, prompt, before=()):
    begun, text = ready(made, VALUE, start, prompt), [*prompt, *before]
    while True:
        base = dice.randrange(start + 1)
        bits, firsts = masks(made, [(sequence, begun, base, text[base:], 1)])
        choices = allowed(bits, firsts[sequence])
        short = [n for n in choices if len(tokenizer.decode([n]).strip()) > 0] or choices
        token = dice.choice(short)
        if dice.random() < 0.3:
            guesses = [token, dice.randrange(1000), dice.randrange(1000)]
            many, first = masks(made, [(sequence, begun, base, text[base:] + guesses, 4)])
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
bits, _ = masks(made, [(1, begun, 0, [1, 2, 3, 4, 5], 5)])
assert all((bits[n] == -1).all() for n in range(4)) and not (bits[4] == -1).all(), "the mask begins at the wrong place"
thinking = schemas.Schemas(settings, VOCABULARY, {"thinking_ends": 151668})
OPENS, CLOSES, TURN = 151667, 151668, 151645
bits, _ = masks(thinking, [(1, ready(thinking, VALUE, 2, [1, OPENS]), 0, [1, OPENS, 7, 8, CLOSES], 4)])
assert all((bits[n] == -1).all() for n in range(3)) and not (bits[3] == -1).all(), "the thinking is bound"
write(thinking, 5, 2, [1, OPENS], [7, 8, CLOSES])
for prompt in ([1, OPENS, 7, CLOSES, 7], [1, OPENS, CLOSES], [OPENS, 7, CLOSES, 1, TURN, 3, OPENS, CLOSES]):
    begun = ready(thinking, VALUE, len(prompt), prompt)
    bits, firsts = masks(thinking, [(6, begun, len(prompt), [], 1)])
    first = allowed(bits, firsts[6])
    assert len(first) < 1000 and OPENS not in first, "a prompt that closes the thinking leaves the reply free"
    assert begun[1] is thinking.begin(0, {"response_format": VALUE, "reply_begins": json.dumps({"from": len(prompt)}).encode()}, prompt[:1], prompt[1:])[1], "the place where a call is cut counts"
    write(thinking, 7, len(prompt), prompt)
long = [1, 2, OPENS, 7, CLOSES, 5]
for end in range(1, len(long)):
    assert thinking.begin(0, {"response_format": VALUE, "reply_begins": json.dumps({"from": len(long)}).encode()}, long[: end - 1], long[end - 1 : end]) is not schemas.UNUSABLE, "a piece of a prompt makes its schema fail"
assert thinking.begin(0, {"response_format": VALUE, "reply_begins": json.dumps({"from": len(long)}).encode()}, long[:4], long[4:])[1].thinking is False, "the last piece of a prompt does not decide"
def asked(sequence, prompt, cut):
    while (begun := thinking.begin(sequence, {"response_format": VALUE, "reply_begins": json.dumps({"from": len(prompt)}).encode()}, prompt[:cut], prompt[cut:])) is False:
        time.sleep(0.01)
    return begun[1].thinking


look, looks = thinking.look, []
thinking.look = lambda prompt: (looks.append(len(prompt)), look(prompt))[1]
plain = [7] * 40000
for cut in (0, 1, 39999, 40000):
    assert asked(20, plain, cut) is None and asked(20, plain + [9, 9], 40002) is None and asked(20, plain, cut) is None
looks.clear()
for n in range(50):
    assert asked(21, plain, 40000) is None
assert len(looks) == 1, "every pass looks through the whole prompt again"
for prompt, wanted in ([OPENS, *plain], True), ([CLOSES, *plain], False), ([7, *plain], None), ([*plain[1:], OPENS, 7], True), ([*plain[1:], CLOSES, 7], False), ([*plain[1:], TURN, 7], None), ([OPENS, *plain[1:], 7], True), ([OPENS, *plain[2:], TURN, 7], None):
    assert asked(21, prompt, 39000) is wanted, "a sequence used again keeps the thoughts of the text before"
for _ in range(400):
    prompt = dice.choices((7, OPENS, CLOSES, TURN), (6, 1, 1, 1), k=dice.randrange(1, 9))
    signs = [token for token in prompt if token != 7][-1:]
    assert asked(dice.randrange(3), prompt, dice.randrange(len(prompt) + 1)) is {OPENS: True, CLOSES: False}.get(*signs or [0]), prompt
thinking.look = look
for prompt in ([1, 2], [1, OPENS, 7, CLOSES, 5, TURN, 3]):
    begun = ready(thinking, VALUE, len(prompt), prompt)
    bits, firsts = masks(thinking, [(8, begun, len(prompt), [], 1)])
    first = allowed(bits, firsts[8])
    assert len(first) < 1000 and OPENS in first, "without a sign in the prompt the reply starts with a thought or with the schema"
    bits, _ = masks(thinking, [(9, begun, len(prompt), [OPENS, 7, CLOSES], 4)])
    assert allowed(bits, 0) == first and all((bits[n] == -1).all() for n in (1, 2)) and len(allowed(bits, 3)) < 1000, "a thought that the reply opens is bound, or what follows it is not"
    write(thinking, 10, len(prompt), prompt, [OPENS, 7, CLOSES])
    brace = next(n for n in first if tokenizer.decode([n]) == "{")
    bits, _ = masks(thinking, [(11, begun, len(prompt), [brace], 1)])
    assert len(allowed(bits, 0)) < 1000, "a reply without a thought is left free"
assert made.begin(0, {"response_format": b'{"type": "text"}', "reply_begins": b'{"from": 1}'}, [0], []) in (False, None)
for bad in (b"{", b'{"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "string", "pattern": "("}}}', b'{"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "array", "contains": {"type": "null"}, "uniqueItems": true}}}'):
    assert ready(made, bad, 1) is schemas.UNUSABLE, bad
errors = io.StringIO()
with contextlib.redirect_stderr(errors):
    for bad in ({"type": "string", "pattern": "MINE("}, {"$ref": "#/$defs/MINE"}, {"type": "MINE"}, {"type": "string", "format": "MINE"}):
        assert ready(made, json.dumps({"type": "json_schema", "json_schema": {"name": "MINE", "schema": bad}}).encode(), 1) is schemas.UNUSABLE, bad
    assert ready(made, b'{"MINE', 1) is schemas.UNUSABLE
lines = [line for line in errors.getvalue().splitlines() if line.startswith("a schema is refused: ")]
assert len(lines) == 5 and "MINE" not in errors.getvalue(), errors.getvalue()
errors = io.StringIO()
with contextlib.redirect_stderr(errors):
    passed = {"type": "object", "properties": {"MINE": {"type": "string", "maxLength": 3, "MINE": 1}}, "not": {"required": ["MINE"]}, "if": {}}
    whole = {"type": "object", "properties": {f"MINE{n}": {"type": "string", word: 1} for n, word in enumerate(("not", "if", "then", "else", "contains", "minContains", "dependentRequired", "$anchor", "additionalItems", "multipleOf", "uniqueItems", "contentSchema"))}}
    tagged = [{"type": "structural_tag", "format": {"type": "tag", "begin": "<MINE>", "content": {"type": "json_schema", "json_schema": schema}, "end": "</MINE>"}} for schema in (passed, whole)]
    for value in [json.dumps(one).encode() for one in ({"type": "json_schema", "json_schema": {"name": "MINE", "schema": passed}}, *tagged)] * 3:
        assert ready(made, value, 1) not in (None, schemas.UNUSABLE), "a schema that was served until now is refused"
lines = [line for line in errors.getvalue().splitlines() if line.startswith("a schema is served")]
assert len(lines) == 3 and "MINE" not in errors.getvalue() and all("if" in line and "not" in line and "an unknown keyword" in line for line in lines[:2]) and lines[2].endswith(" more"), errors.getvalue()
def follows(schema, text):
    begun = ready(made, json.dumps({"type": "json_schema", "json_schema": {"name": "x", "schema": schema}}).encode(), 0)
    assert begun is not schemas.UNUSABLE, schema
    tokens = [*tokenizer.encode(json.dumps(text)), made.ends[0]]
    bits, _ = masks(made, [(9999, begun, 0, tokens[:-1], len(tokens) - 1)])
    first, _ = masks(made, [(9998, begun, 0, [], 1)])
    return all(int(row[token >> 5]) >> (token & 31) & 1 for row, token in zip([*first, *bits], tokens))


PARTS = [tokenizer.decode([token]) for token in range(151643)]
SIGNS, BLANK = {token for token, part in enumerate(PARTS) if set(part) & set('"\\') and part == part.strip()}, {token for token, part in enumerate(PARTS) if not part.strip()}
for form in ({"type": "json_schema", "json_schema": {"name": "x", "schema": (word := {"type": "string", "pattern": "^价格.{1,6}$"})}},
             {"type": "structural_tag", "format": {"type": "tag", "begin": "<a>", "content": {"type": "json_schema", "json_schema": {"type": "object", "properties": {"a": word}, "required": ["a"], "additionalProperties": False}}, "end": "</a>"}}):
    begun = ready(made, json.dumps(form).encode(), 0)
    for _ in range(12):
        text = []
        while not (free := set(allowed(masks(made, [(9997, begun, 0, text, 1)])[0], 0))) & set(made.ends):
            assert len(text) < 60, "a reply does not come to its end"
            text.append(dice.choice(sorted(free & SIGNS or free - BLANK or free)))
        text = tokenizer.decode(text)
        reply = json.loads(text.removeprefix("<a>").removesuffix("</a>"))
        assert (reply["a"] if isinstance(reply, dict) else reply).startswith("价格"), text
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
    assert right and wrong and all(follows(both, {"a": text}) for text in right) and not any(follows(both, {"a": text}) for text in wrong), f"{form} and its pattern do not hold together"
TAB, LINE = (tokenizer.encode(sign)[0] for sign in "\t\n")
LIMITED = {"type": "object", "properties": {"a": {"type": "string", "minLength": 3, "maxLength": 12}, "b": {"type": "array", "items": {"type": "string", "maxLength": 9}, "maxItems": 3}, "c": {"type": "object", "propertyNames": {"maxLength": 8}, "additionalProperties": {"type": "null"}}}, "required": ["a", "b", "c"], "additionalProperties": False}
spelled = [tokenizer.decode([n]) for n in range(VOCABULARY)]
signs = {n for n, text in enumerate(spelled) if any(ord(sign) < 32 and sign not in "\n\r" for sign in text)}
closing = {n for n, text in enumerate(spelled) if n in made.ends or any(sign in text for sign in '"}],:')}


def random_reply(made, sequence, schema, value=None):
    begun, text = ready(made, value or json.dumps({"type": "json_schema", "json_schema": {"name": "x", "schema": schema}}).encode(), 0), []
    while not text or text[-1] not in made.ends:
        bits, firsts = masks(made, [(sequence, begun, 0, text, 1)])
        free = allowed(bits, firsts[sequence])
        assert free and signs.isdisjoint(free), "a control character may stand in a JSON text"
        near = [n for n in free if n in closing]
        text.append(dice.choice(near if near and dice.random() < 0.6 else free))
    return tokenizer.decode(text[:-1])


for n in range(25):
    json.loads(random_reply(made, 5000 + n, LIMITED))
DEMANDS = {"type": "string", "pattern": "^a\t$"}
begun, first = ready(made, json.dumps({"type": "json_schema", "json_schema": {"name": "x", "schema": DEMANDS}}).encode(), 0), tokenizer.encode('"a')
with contextlib.redirect_stderr(io.StringIO()) as said:
    while False in (late := made.mask([(5100, begun, 0, first, 1)])[2]).values():
        pass
    assert late[5100].judge([7]) is None
assert said.getvalue() == "a request with a schema fails, no token is left that its reply could go on with\n", "a row without a token goes to the card, or nobody says why it does not"
assert set(SPANS) == set(STRING_SUPPORTED_FORMATS), "vLLM knows other formats than these"
for form, span in SPANS.items():
    assert spans({"type": "string", "format": form}) == span, f"the grammar for {form} takes texts of {spans({'type': 'string', 'format': form})} characters, and not of {span}"
for form, pattern in PAIRS:
    least, most = sre.parse(pattern).getwidth()
    assert least >= SPANS[form][0] and (SPANS[form][1] is None or most <= SPANS[form][1]), f"zod's {form} takes texts of {least} to {most} characters"


def asks(form, more, **limits):
    schema = {"type": "object", "properties": {"strict": {"type": "string", "format": form, **limits}}, "required": ["strict"]}
    return ready(made, json.dumps({"type": "json_schema", "json_schema": {"name": "MINE", "schema": schema, **more}}).encode(), 0) is not schemas.UNUSABLE


with contextlib.redirect_stderr(io.StringIO()) as said:
    for more in ({"strict": True}, {"strict": False}, {"strict": None}, {}):
        assert asks("uri", more, minLength=1) and asks("uuid", more, minLength=36, maxLength=36), f"a length that the format holds anyway is refused with {more}"
    assert "a schema is served" not in said.getvalue(), "a length that nothing is lost by is named"
    for more in ({"strict": True}, {}):
        assert not asks("uri", more, minLength=3) and not asks("uri", more, minLength=1, maxLength=2083) and not asks("uuid", more, maxLength=35), "a length that nothing holds is served"
    assert "served" not in said.getvalue(), "a schema that is refused is called served"
    assert asks("MINE", {}, pattern="^a+$") and said.getvalue().count("a schema is served, but its replies are not held to: a format that vLLM does not know\n") == 1 and "MINE" not in said.getvalue(), said.getvalue()
address = {"type": "string", "format": "uri", "minLength": 1}
others = {"$ref": "#/$defs/a", "anyOf": [{"type": "string"}, {"type": "null"}], "oneOf": [{"type": "string"}, {"type": "null"}], "allOf": [{"type": "string"}], "enum": ["", "a"], "const": ""}
assert set(others) == INSTEAD, "a keyword that stands in a format's stead is not tried"
with contextlib.redirect_stderr(io.StringIO()) as said:
    for name, value in others.items():
        for strict in ({"strict": True}, {}):
            for limits in ({"minLength": 1}, {"format": "MINE", "pattern": "^a+$"}):
                whole = {"$defs": {"a": {"type": "string"}}, "type": "object", "properties": {"to": {"type": "string", "format": "uri", name: value, **limits}}}
                begun = ready(made, json.dumps({"type": "json_schema", "json_schema": {"name": "x", "schema": whole, **strict}}).encode(), 0)
                assert begun is schemas.UNUSABLE, f"{limits} beside {name} is served, and nothing holds it"
assert "served" not in said.getvalue(), "a schema that is refused is called served"
for name in ("anyOf", "oneOf", "allOf"):
    assert follows({name: [address]}, "https://a.b") and not follows({name: [address]}, ""), f"an address inside {name} is refused or not held"
assert follows(address, "https://a.b/c?d=e") and not follows(address, "a b") and not follows(address, ""), "the format of an address does not hold"
handed, compile_grammar = [], made.backend.compile_grammar
made.backend.compile_grammar = lambda *given, **more: (handed.append(given), compile_grammar(*given, **more))[1]
with contextlib.redirect_stderr(io.StringIO()):
    for strict in ({"strict": True}, {"strict": False}, {}):
        inner = {"type": "object", "properties": {"to": {**address, "maxLength": 2083}}, "required": ["to"], **strict}
        for content in ({"type": "json_schema", "json_schema": inner}, {"type": "json_schema", "json_schema": inner, **strict}):
            whole = {"type": "structural_tag", "format": {"type": "tag", "begin": "<a>", "content": content, "end": "</a>"}, **strict}
            begun = ready(made, json.dumps(whole).encode(), 0)
            assert begun is not schemas.UNUSABLE and json.loads(handed[-1][1]) == whole, f"a tool's schema is refused or changed, with {strict} in it"
made.backend.compile_grammar = compile_grammar
assert len(handed) == 5, handed
with contextlib.redirect_stderr(io.StringIO()) as said:
    broken = {"type": "object", "properties": {"a": {"type": "string", "pattern": "^.{0,200}$"}}, "not": {}}
    assert ready(made, json.dumps({"type": "json_schema", "json_schema": {"name": "x", "schema": broken}}).encode(), 0) is schemas.UNUSABLE
assert "served" not in said.getvalue() and "a schema is refused" in said.getvalue(), "the log says served, and then refused"
QUOTE, A, B = (tokenizer.encode(sign)[0] for sign in '"ab')
begun = ready(made, json.dumps({"type": "json_schema", "json_schema": {"name": "x", "schema": {"type": "string", "pattern": "^(a\t|b)$"}}}).encode(), 0)
while False in (given := made.mask([(5101, begun, 0, [QUOTE, A, 7], 3), (5102, begun, 0, [QUOTE, B], 2)]))[2].values():
    pass
bits, firsts, late = given
assert set(late) == {5101} and {A, B} <= set(allowed(bits, firsts[5101])) and len(allowed(bits, firsts[5101] + 1)) == VOCABULARY, "a guess after which no token is left is not found, or its row goes to the card empty"
with contextlib.redirect_stderr(io.StringIO()) as said:
    assert late[5101].judge([B, 3, 4]) == [B, 3, 4] and late[5101].judge(None) is None and not said.getvalue(), "a wrong guess changes a reply"
    assert late[5101].judge([A, 3, 4]) is None and said.getvalue(), "a right guess gives a token that was chosen without a rule"
begun, usual, thinking.readable = ready(thinking, VALUE, 2, [1, 2]), thinking.readable, np.zeros_like(thinking.readable)
assert allowed(masks(thinking, [(5103, begun, 2, [], 1)])[0], 0) == [OPENS], "a prompt that may still think fails although a thought may begin"
thinking.readable = usual
TAG = {"type": "structural_tag", "structures": [{"begin": "<call>", "schema": LIMITED, "end": "</call>"}], "triggers": ["<call>"]}
begun = ready(made, json.dumps(TAG).encode(), 0)
matcher, blank = schemas.xgrammar.GrammarMatcher(begun[0][0], override_stop_tokens=made.ends), lambda: made.blank(1)
for text, free in (("so < it", True), ("<call>", False), ('{"', False)):
    assert matcher.accept_string(text)
    before, after = blank(), blank()
    matcher.fill_next_token_bitmask(before, 0)
    assert made.free(matcher) is free, f"after {text} any text may follow, or it may not: {free}"
    matcher.fill_next_token_bitmask(after, 0)
    assert torch.equal(before, after), "asking whether any text may follow changes the mask"
assert TAB in allowed(masks(made, [(5200, begun, 0, tokenizer.encode("so"), 1)])[0], 0), "free text beside a call has lost its tabs"
begun = ready(thinking, json.dumps({"type": "json_schema", "json_schema": {"name": "x", "schema": LIMITED}}).encode(), 2, [1, OPENS])
bits, _ = masks(thinking, [(5300, begun, 2, [7, CLOSES], 3)])
assert TAB in allowed(bits, 0) and TAB in allowed(bits, 1) and TAB not in allowed(bits, 2), "the thoughts have lost their tabs, or the reply has not"
steps, times = write(made, 99, 0, []), []
for turn in range(20):
    begun = ready(made, VALUE, 0)
    for n in range(len(steps)):
        began = time.perf_counter()
        masks(made, [(100 * (turn + 1) + s, begun, 0, steps[:n], 1) for s in range(16)])
        times.append(time.perf_counter() - began)
print(f"16 masks take {1e6 * sorted(times)[len(times) // 2]:.0f} us")
print("ok   replies follow their schema, and what cannot be used is refused")
