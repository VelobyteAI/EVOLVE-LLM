import itertools
import json
import random
import re
import sys
import time
from os.path import abspath, dirname, exists

import jsonschema
import numpy as np
import torch
import xgrammar
from vllm.v1.structured_output.backend_xgrammar import STRING_SUPPORTED_FORMATS, has_xgrammar_unsupported_json_features
from xgrammar.testing import _is_grammar_accept_string as takes

sys.path.insert(0, dirname(abspath(__file__)))
from keywords import BINDING, FIELDS, KNOWN, NOTES, UNREADABLE, loose, loose_tag, page
from patterns import held as simple, readable, settled, spelt
from zod import PAIRS

STRING, INTEGER, OBJECT, ARRAY = ({"type": kind} for kind in ("string", "integer", "object", "array"))
AB = {"a": INTEGER, "b": INTEGER}
HOLDS = [
    (STRING, "x", 1), (INTEGER, 1, "x"), ({"type": "number"}, 1.5, "x"), ({"type": "boolean"}, True, 1), ({"type": "null"}, None, 1), (ARRAY, [1], 1), (OBJECT, {"q": 1}, 1), ({"type": ["string", "null"]}, None, 1),
    ({**STRING, "minLength": 2}, "ab", "a"), ({**STRING, "maxLength": 2}, "ab", "abc"), ({**STRING, "pattern": "^a[bc]+$"}, "abc", "b"), ({**STRING, "pattern": "^a$|^b$"}, "b", "ab"),
    ({**INTEGER, "minimum": 3}, 3, 2), ({**INTEGER, "maximum": 3}, 3, 4), ({**INTEGER, "exclusiveMinimum": 3}, 4, 3), ({**INTEGER, "exclusiveMaximum": 3}, 2, 3), ({"type": "number", "minimum": 1.5}, 1.5, 1.4), ({"type": "number", "exclusiveMaximum": 1.5}, 1.4, 1.5),
    ({"type": ["integer", "string"], "maximum": 3, "maxLength": 1}, 3, 4), ({"type": ["integer", "string"], "maximum": 3, "maxLength": 1}, "a", "ab"),
    ({**ARRAY, "items": INTEGER}, [1], ["a"]), ({**ARRAY, "items": INTEGER, "minItems": 2}, [1, 2], [1]), ({**ARRAY, "items": INTEGER, "maxItems": 1}, [1], [1, 2]), ({**ARRAY, "prefixItems": [INTEGER, STRING]}, [1, "a"], ["a", 1]),
    ({**ARRAY, "prefixItems": [INTEGER], "items": False}, [1], [1, 2]), ({**ARRAY, "prefixItems": [INTEGER], "unevaluatedItems": False}, [1], [1, 2]),
    ({**OBJECT, "properties": AB}, {"a": 1}, {"a": "x"}), ({**OBJECT, "properties": AB, "required": ["b"]}, {"b": 1}, {"a": 1}), ({**OBJECT, "properties": AB, "additionalProperties": False}, {"a": 1}, {"c": 1}),
    ({**OBJECT, "properties": AB, "additionalProperties": STRING}, {"c": "x"}, {"c": 1}), ({**OBJECT, "properties": AB, "unevaluatedProperties": False}, {"a": 1}, {"c": 1}), ({**OBJECT, "additionalProperties": INTEGER}, {"c": 1}, {"c": "x"}),
    ({**OBJECT, "properties": AB, "minProperties": 2}, {"a": 1, "b": 1}, {"a": 1}), ({**OBJECT, "properties": AB, "maxProperties": 1}, {"a": 1}, {"a": 1, "b": 1}), ({**OBJECT, "additionalProperties": True, "maxProperties": 1}, {"a": 1}, {"a": 1, "b": 1}),
    ({**OBJECT, "patternProperties": {"^x$": INTEGER}}, {"x": 1}, {"x": "a"}), ({**OBJECT, "propertyNames": {"pattern": "^x$"}}, {"x": 1}, {"y": 1}), ({**OBJECT, "propertyNames": {"pattern": "^x$"}, "additionalProperties": INTEGER}, {"x": 1}, {"x": "a"}), ({**OBJECT, "propertyNames": {"type": "string"}, "additionalProperties": INTEGER}, {"y": 1}, {"y": "a"}),
    ({**OBJECT, "properties": {"a": INTEGER, "b": {"$ref": "#/properties/a"}}}, {"b": 1}, {"b": "x"}), ({**OBJECT, "properties": {"a": {**ARRAY, "items": INTEGER}, "b": {"$ref": "#/properties/a/items"}}}, {"b": 1}, {"b": "x"}), ({**STRING, "nullable": True}, "a", None), ({"properties": AB, "required": ["a"]}, {"a": 1}, {"b": 1}), ({"items": INTEGER}, [1], ["a"]), ({**OBJECT, "properties": AB, "additionalProperties": False, "minProperties": 1, "required": ["a"]}, {"a": 1}, {"b": 1}),
    ({**OBJECT, "properties": AB, "required": ["a"], "maxProperties": 1}, {"a": 1}, {"a": 1, "b": 1}), ({**OBJECT, "properties": AB, "additionalProperties": INTEGER, "maxProperties": 1}, {"c": 1}, {"a": 1, "c": 1}),
    ({"enum": ["a", 1]}, "a", "b"), ({"const": "a"}, "a", "b"), ({"type": "string", "enum": ["a"]}, "a", "b"),
    ({"$ref": "#/$defs/x", "$defs": {"x": INTEGER}}, 1, "a"), ({"$ref": "#/definitions/x", "definitions": {"x": INTEGER}}, 1, "a"), ({"anyOf": [INTEGER, STRING]}, 1, None), ({"oneOf": [INTEGER, STRING]}, 1, None), ({"allOf": [INTEGER]}, 1, "a"), ({"type": "string", "anyOf": [{**STRING, "maxLength": 1}, {"const": "ab"}]}, "a", 1), ({"type": "integer", "$ref": "#/$defs/x", "$defs": {"x": INTEGER}}, 1, "a"),
    ({"oneOf": [{**OBJECT, "properties": {"k": {"const": way}, "v": INTEGER}, "required": ["k"]} for way in ("a", "b")]}, {"k": "b"}, {"k": "c"}),
    ({"type": "object", "properties": {"next": {"anyOf": [{"type": "null"}, {"$ref": "#"}]}}, "required": ["next"]}, {"next": {"next": None}}, {"next": 1}),
]
FORMATS = {"email": ("a@b.co", "a"), "date": ("2020-01-31", "2020-13-01"), "time": ("10:20:30Z", "25:00:00Z"), "date-time": ("2020-01-31T10:20:30Z", "2020-01-31"), "duration": ("P1D", "1D"), "ipv4": ("1.2.3.4", "1.2.3.400"),
           "ipv6": ("::1", "1.2"), "hostname": ("a.b", "-a"), "uuid": ("123e4567-e89b-12d3-a456-426614174000", "123"), "uri": ("http://a.b/c", "a b"), "uri-reference": ("/a", "a b"), "uri-template": ("/a/{b}", "/a/{b"),
           "json-pointer": ("/a", "a"), "relative-json-pointer": ("1/a", "/a")}
LOOSE = [
    {"minLength": 2}, {"properties": AB, "minProperties": 1}, {"items": INTEGER, "minItems": 1}, {"required": ["a"]}, {**STRING, "maxlength": 1}, {**STRING, "pattern": "^a$", "maxLength": 3}, {**STRING, "format": "date", "maxLength": 3}, {**STRING, "format": "odd"}, {**STRING, "contentEncoding": "base64"}, {**STRING, "minimum": 3},
    {**INTEGER, "multipleOf": 2}, {**INTEGER, "minLength": 1}, {**INTEGER, "minimum": "3"}, {**INTEGER, "minimum": True}, {**STRING, "minLength": -1}, {**STRING, "minLength": 1.5}, {"type": "strin"}, {"type": []},
    {"type": "string", "enum": ["a", 1]}, {"type": "string", "enum": ["a"], "maxLength": 0}, {"const": "a", "enum": ["b"]}, {"enum": []}, {"type": "string", "const": 1},
    {**ARRAY, "uniqueItems": True}, {**ARRAY, "contains": INTEGER}, {**ARRAY, "minContains": 1}, {**ARRAY, "items": [INTEGER]}, {**ARRAY, "additionalItems": False}, {**ARRAY, "unevaluatedItems": INTEGER},
    {**OBJECT, "required": ["a"]}, {**OBJECT, "properties": AB, "required": ["c"]}, {**OBJECT, "dependentRequired": {"a": ["b"]}}, {**OBJECT, "properties": AB, "dependentSchemas": {}}, {**OBJECT, "properties": AB, "patternProperties": {"^x$": INTEGER}},
    {**OBJECT, "patternProperties": {"^x$": INTEGER, "^y$": STRING}}, {**OBJECT, "propertyNames": {"pattern": "^x$"}, "required": ["a"]}, {**OBJECT, "propertyNames": {"maxLength": 1}}, {**OBJECT, "propertyNames": {"type": "integer"}}, {**OBJECT, "propertyNames": {"pattern": "^x$"}, "additionalProperties": False}, {**OBJECT, "properties": {"a": False}}, {**OBJECT, "properties": AB, "anyOf": [{"required": ["a"]}, {"required": ["b"]}]},
    {"$ref": "#/$defs/x", "maximum": 1, "$defs": {"x": INTEGER}}, {"$ref": "#/$defs/y"}, {"$ref": "#/properties/a"}, {**OBJECT, "properties": {"a": {"$ref": "#/properties"}}}, {**OBJECT, "properties": {"a": INTEGER, "b": {"$ref": "#/properties/a/type"}}}, {**ARRAY, "prefixItems": [{"$ref": "#/prefixItems/0"}]}, {"anyOf": [INTEGER, {**ARRAY, "items": {"$ref": "#/anyOf/0"}}]}, {"$ref": "#q", "$defs": {"x": {"$anchor": "q"}}}, {"$ref": "#/$defs/x", "$defs": {"x": {"$ref": "#/$defs/x"}}}, {"$ref": "#"}, {"$ref": "#/$defs/x", "$defs": {"x": {**INTEGER, "not": {}}}},
    {"type": "string", "anyOf": [STRING, INTEGER]}, {"anyOf": [STRING, INTEGER], "maxLength": 1}, {"anyOf": []}, {"oneOf": [INTEGER, {"type": "number"}]}, {"oneOf": [STRING, {"enum": ["a"]}]}, {"oneOf": [{**OBJECT, "properties": AB}, {**OBJECT, "properties": AB}]}, {"allOf": [INTEGER, {**INTEGER, "maximum": 2}]}, {"allOf": [INTEGER], "maximum": 2}, {"allOf": []},
    {"not": STRING}, {"if": STRING, "then": {"maxLength": 1}}, {**INTEGER, "not": {"const": 1}}, {"$dynamicRef": "#x"}, {**ARRAY, "items": {"$id": "http://a.b", **INTEGER}}, False, "x", None,
    *({**STRING, "pattern": pattern} for pattern in ("^(?!ab)a.*$", "^a(?=b).*$", "a^b", "a$b", "^(a$|b)c$", "(a|^b)", "a\\|^b", "^\\Aa$", "^\\p{L}$", "^(a)\\1$", "^a\\b$", "(?i)^a$", 5)),
]
NEST = {"items": lambda bad: {**ARRAY, "items": bad}, "prefixItems": lambda bad: {**ARRAY, "prefixItems": [STRING, bad]}, "properties": lambda bad: {**OBJECT, "properties": {"a": bad}}, "additionalProperties": lambda bad: {**OBJECT, "additionalProperties": bad},
        "patternProperties": lambda bad: {**OBJECT, "patternProperties": {"^x$": bad}}, "anyOf": lambda bad: {"anyOf": [STRING, bad]}, "oneOf": lambda bad: {"oneOf": [bad]}, "allOf": lambda bad: {"allOf": [bad]}, "$defs": lambda bad: {**STRING, "$defs": {"x": bad}}, "definitions": lambda bad: {**STRING, "definitions": {"x": bad}}}


def text(value):
    return json.dumps(value, ensure_ascii=False)


def grammar(schema):
    return xgrammar.Grammar.from_json_schema(json.dumps(schema))


used = set()
for schema, good, bad in HOLDS + [({**STRING, "format": name}, *texts) for name, texts in FORMATS.items()]:
    assert not loose(schema), f"this schema should bind whole, and {loose(schema)} is named: {schema}"
    held = grammar(schema)
    assert takes(held, text(good)), f"{schema} should take {good!r}"
    assert not takes(held, text(bad)), f"{schema} takes {bad!r}, so its keyword does not bind"
    used |= set(schema)
assert BINDING <= used, f"listed, but not shown to bind: {BINDING - used}"
assert not loose({**INTEGER, **dict.fromkeys(NOTES, "x"), "$id": "http://a.b", "x-mine": 1}) and not loose({}) and not loose(True)
for bad in LOOSE:
    assert loose(bad), f"nothing is named for this schema: {bad}"
for name, nest in NEST.items():
    assert not loose(nest(INTEGER)) and loose(nest({**INTEGER, "multipleOf": 2})) == ["multipleOf"], f"a schema under {name} is not looked at"
SECRETS = [{**STRING, "Q1": 1}, {**STRING, "pattern": "^Q1(?!x)$"}, {**STRING, "format": "Q1"}, {"$ref": "#/Q1"}, {"type": "Q1"}, {"type": "string", "enum": ["Q1", 1]}, {**OBJECT, "properties": {"Q1": {"Q1": 1}}, "required": ["Q1x"]}, {"oneOf": [{"const": "Q1"}, {"const": "Q1"}]}, {"anyOf": [STRING], "Q1": 1}, {"Q1": 1}]
for schema in SECRETS:
    assert loose(schema) and "Q1" not in " ".join(loose(schema)), f"the client's own words go into the log: {loose(schema)}"
assert set(sum((what.replace(" together", "").replace(" as it is written here", "").split(" and ") for bad in LOOSE for what in loose(bad) if " with" not in what and " to " not in what and "no object" not in what), [])) <= KNOWN | {"an unknown keyword"}

def ring(kind, first):
    own, back = {"kind": {"const": kind}}, {"next": {"$ref": f"#/$defs/{kind}"}}
    return {**OBJECT, "properties": {**back, **own} if first else {**own, **back}, "required": ["next", "kind"]}


for first in (True, False):
    assert loose({"oneOf": [{"$ref": "#/$defs/A"}, {"$ref": "#/$defs/B"}], "$defs": {kind: ring(kind, first) for kind in "AB"}}) == [], "two schemas that lead back to themselves are not told apart"
assert loose({"oneOf": [{"$ref": "#/$defs/A"}, {"$ref": "#/$defs/B"}], "$defs": {kind: {**OBJECT, "properties": {"next": {"$ref": f"#/$defs/{kind}"}}, "required": ["next"]} for kind in "AB"}})
deep = STRING
for _ in range(5000):
    deep = {"type": "array", "items": deep}
wide = {"oneOf": [{**OBJECT, "properties": {f"p{n}": INTEGER for n in range(300)}, "required": [f"p{n}" for n in range(300)]} for _ in range(60)]}
many = {"oneOf": [{"enum": [f"{way} {n}" for n in range(300)]} for way in range(60)]}
ways = {"oneOf": [{**OBJECT, "properties": {"k": {"const": way}}, "required": ["k"]} for way in range(60)]}
again = {**OBJECT, "properties": {f"p{n}": {"anyOf": [{"$ref": "#/$defs/x"}, STRING]} for n in range(3000)}, "$defs": {"x": {"enum": list(range(20000))}}, "not": {}}
chain = {"$ref": "#/$defs/0", "$defs": {str(n): {"$ref": f"#/$defs/{n + 1}"} for n in range(9000)}}
for large in (ways, {"oneOf": [{"enum": list(range(5000))}, {"enum": list(range(5000, 10000))}]}, {"oneOf": [{"enum": [[n, {"a": 1}] for n in range(5000)]}, {"enum": [[n, {"a": 2}] for n in range(5000)]}]}):
    begun = time.monotonic()
    assert not loose(large) and time.monotonic() - begun < 1, "two long lists of values are not told apart, or not soon"
assert loose({"oneOf": [{"enum": [[1, {"a": 1}]]}, {"enum": [[1.0, {"a": 1.0}]]}]}), "the same value written in two ways counts as two"
begun = time.monotonic()
assert loose_tag({"type": "structural_tag", "format": {"type": "or", "elements": [{"type": "json_schema", "json_schema": ways}] * 300}}) == ["something in it that could not be judged"] and time.monotonic() - begun < 3, "each schema of a structural tag has steps of its own"
for hard in (deep, wide, many, again, chain, {"type": "string", 5: 1}, {"$ref": ["x"]}, {"enum": 5}, {"properties": 5, "type": {"a": 1}}, {"type": [[1]]}):
    begun = time.monotonic()
    assert loose(hard) and loose_tag({"type": "structural_tag", "format": {"type": "json_schema", "json_schema": hard}}) and time.monotonic() - begun < 3, "a schema that cannot be judged has to be served, and soon"
shared = f"{dirname(abspath(__file__))}/../../library/engine/strict_schema/shared"
if exists(f"{shared}/sent.json"):
    rule, sent = (json.load(open(f"{shared}/{name}.json")) for name in ("rule", "sent"))
    let = {name: one["json_schema"]["schema"] for name, one in sent["sent"].items() if one["refused_for"] is None and "schema" in one["json_schema"]}
    served = {name: made for name, schema in let.items() if not has_xgrammar_unsupported_json_features(made := settled(schema, STRING_SUPPORTED_FORMATS, True))}
    named = {name: loose(schema) for name, schema in served.items()}
    assert len(served) > 100 and not any(named.values()), f"the engine lets through what does not hold a reply here: { {name: found for name, found in named.items() if found} }"
    assert set(rule["describes"]) <= NOTES | {"$defs", "definitions"} and {*rule["stands_alone"], *rule["needs_a_type"], *rule["stands_for_a_type"]} <= BINDING, "the engine's list has other keywords"
    refused = sorted(set(let) - set(served))
    print(f"ok   {len(served)} schemas that the engine lets through hold a reply here, and {len(refused)} are refused: {', '.join(refused)}")
else:
    print("skip the engine's own list is not there yet: library/engine/strict_schema/shared")
content = {"type": "json_schema", "json_schema": {**OBJECT, "properties": AB}}
tag = {"type": "tag", "begin": "<a>", "content": content, "end": "</a>"}
FORMS = [content, tag, {"type": "sequence", "elements": [{"type": "const_string", "value": "x"}, tag]}, {"type": "or", "elements": [tag]}, {"type": "triggered_tags", "triggers": ["<a>"], "tags": [tag], "at_least_one": True}, {"type": "tags_with_separator", "tags": [tag], "separator": ","},
         {"type": "optional", "content": tag}, {"type": "plus", "content": tag}, {"type": "star", "content": tag}, {"type": "repeat", "content": tag, "min": 1, "max": 2}, {"type": "dispatch", "rules": [["<a>", content]]}, {"type": "token_dispatch", "rules": [[1, content]]},
         {"type": "token_triggered_tags", "trigger_tokens": [1], "tags": [tag]}]
for form in FORMS:
    whole = {"type": "structural_tag", "format": form}
    assert not loose_tag(whole), f"this form should bind whole, and {loose_tag(whole)} is named: {form}"
    spoilt = json.loads(json.dumps(whole).replace('"json_schema": {', '"json_schema": {"not": {}, '))
    assert spoilt != whole and loose_tag(spoilt), f"a bad schema in this form is not seen: {form}"
    assert loose_tag({**whole, "format": {**form, "at_least_on": True}}) == ["an unknown field of a structural tag"], f"a misspelt field is passed over: {form}"
assert {form["type"] for form in FORMS} | {"any_text", "token", "exclude_token", "any_tokens", "grammar", "regex", "const_string"} | {"structural_tag", "qwen_xml_parameter"} == set(FIELDS), "xgrammar has other forms than these"
assert loose_tag({"type": "structural_tag", "format": {**content, "style": "qwen_xml"}}) and loose_tag({"type": "structural_tag", "format": {"type": "regex", "pattern": "a(?!b)"}})
assert page() in open(f"{dirname(abspath(__file__))}/README.md").read(), "the page does not have the table that keywords.py gives:\n" + page()

dice = random.Random(8)
LETTERS = [chr(code) for code in range(32, 127)]
info = xgrammar.TokenizerInfo([*LETTERS, "<end>"], stop_token_ids=[len(LETTERS)])
compiler = xgrammar.GrammarCompiler(info, max_threads=1)


def some(depth):
    pick = dice.choice
    if depth and dice.random() < 0.5:
        kind = pick(["array", "object", "object", "anyOf", "oneOf", "allOf", "$ref"])
        if kind in ("anyOf", "oneOf"):
            return {kind: [some(depth - 1) for _ in range(pick([1, 2]))]}
        if kind == "allOf":
            return {kind: [some(depth - 1)]}
        if kind == "$ref":
            return {"$ref": pick(["#/$defs/x", "#/$defs/y", "#/properties/a", "#/items", "#/anyOf/0"])}
        ways = {"items": lambda: some(depth - 1), "prefixItems": lambda: [some(depth - 1)], "minItems": lambda: pick([0, 1, 2]), "maxItems": lambda: pick([1, 2, 3]), "unevaluatedItems": lambda: False} if kind == "array" else {
            "properties": lambda: {name: some(depth - 1) for name in pick(["a", "ab", "abc"])}, "required": lambda: list(pick(["a", "b", "ab"])), "additionalProperties": lambda: pick([True, False, some(0)]), "minProperties": lambda: pick([0, 1, 2]), "maxProperties": lambda: pick([1, 2]),
            "patternProperties": lambda: {pick(["^x$", "^[ab]$"]): some(0)}, "propertyNames": lambda: pick([{"pattern": "^x$"}, {"pattern": "^[ab]$"}, {"type": "string"}])}
    else:
        kind = pick(["string", "integer", "number", "boolean", "null", ["integer", "string"], ["number", "null"]])
        if dice.random() < 0.15:
            return pick([{"enum": ["a", 1]}, {"const": "b"}, {"enum": [1, 2], "type": "integer"}, {"enum": [None, "a"], "type": "string"}])
        ways = {"minLength": lambda: pick([0, 1, 2]), "maxLength": lambda: pick([2, 3]), "pattern": lambda: pick(["^a+$", "b", "^a|b$", "^(a|b)c$", "^[^a]$", "^\\d{2}$"]), "minimum": lambda: pick([-5, 0, 2]), "maximum": lambda: pick([3, 20, 1000]),
                "exclusiveMinimum": lambda: pick([-1, 1]), "exclusiveMaximum": lambda: pick([4, 7])}
    names = dice.sample(sorted(ways), pick([0, 1, 1, 2, 2, 3]) if len(ways) > 2 else 1)
    made = {"type": kind, **{name: ways[name]() for name in names if dice.random() < 0.8}}
    if dice.random() < 0.05:
        made.update(pick([{"not": STRING}, {"multipleOf": 2}, {"uniqueItems": True}, {"dependentRequired": {"a": ["b"]}}, {"maximun": 1}, {"minContains": 1}]))
    return made


def writes(compiled):
    matcher, out, bits = xgrammar.GrammarMatcher(compiled), "", torch.zeros((1, 3), dtype=torch.int32)
    for step in range(400):
        matcher.fill_next_token_bitmask(bits, 0)
        words = bits[0].numpy().view(np.uint32)
        free = [n for n in range(len(LETTERS) + 1) if words[n >> 5] >> (n & 31) & 1]
        if len(LETTERS) in free and dice.random() < 0.5 or free == [len(LETTERS)]:
            return out
        free = [n for n in free if n < len(LETTERS) and LETTERS[n] not in " \\"] or free
        near = [n for n in free if LETTERS[n] in '"}]:,abcx1' + "0" * (step < 40)] or free
        token = dice.choice(near if dice.random() < 0.9 else free)
        assert matcher.accept_token(token)
        out += LETTERS[token]


kept = tried = written = 0
for _ in range(8000):
    schema = {**some(2), "$defs": {"x": some(1), "y": some(0)}}
    tried += 1
    if loose(schema):
        continue
    try:
        compiled = compiler.compile_json_schema(json.dumps(schema))
    except Exception:
        continue
    kept += 1
    judge = jsonschema.Draft202012Validator(schema)
    for _ in range(12):
        out = writes(compiled)
        if out is not None:
            written += 1
            assert judge.is_valid(json.loads(out)), f"the grammar for {json.dumps(schema)} writes {out}"
assert kept > 800 and written > 5000, (tried, kept, written)
ATOMS = ['"', "\\\\", '\\"', r"\x22", r"\u0022", r"\u{5c}", "a", "b", '["a]', '["]', '[^"]', '["\\\\]', "[!-#]", '["-"]', ".", r"\d", r"\n", '["\\n]', r"[\\-\]]", "é", '[a-c"]', r"[\x5c]", r'[\s"]']
SHORT = ["".join(parts) for count in range(4) for parts in itertools.product('ab"\\\n!#5cné[] ', repeat=count)]


def drawn(depth):
    ways = []
    for _ in range(dice.choice([1, 1, 1, 2])):
        ways.append("".join((dice.choice(ATOMS) if not depth or dice.random() < 0.7 else f"{dice.choice(['(', '(?:'])}{drawn(depth - 1)})") + dice.choice([""] * 5 + ["?", "*", "+", "{0}", "{1,2}", "{0,1}", "+?", "{2}?", "??"]) for _ in range(dice.randrange(1, 4))))
    return "|".join(ways)


found = {True: 0, False: 0}
for _ in range(200):
    pattern = spelt(f"^(?:{drawn(2)})$")
    if not simple(pattern):
        continue
    try:
        made = grammar({**STRING, "pattern": pattern})
    except Exception:
        continue
    texts = [text for text in SHORT if takes(made, f'"{text}"')]
    if set(texts) - {""}:
        found[readable(pattern)] += 1
        assert readable(pattern) != any(set(text) & set('"\\\n') for text in texts), f"{pattern!r} is judged wrongly, it takes {texts[:3]}"
assert min(found.values()) > 40, found
assert all(readable(pattern) for _, pattern in PAIRS), "a pattern of zod's is taken to ask for a quote"
for schema in ({**STRING, "pattern": '^a"b$'}, {**OBJECT, "patternProperties": {r"^\\$": INTEGER}}, {**OBJECT, "propertyNames": {"pattern": r"^\t$"}}, {**OBJECT, "properties": {"a": {**STRING, "pattern": r"^\n$"}}}):
    assert loose(schema) == [UNREADABLE], f"{schema}: {loose(schema)}"
    assert loose_tag({"type": "structural_tag", "format": {"type": "tag", "begin": "<a>", "content": {"type": "json_schema", "json_schema": schema}, "end": "</a>"}}) == [UNREADABLE]
SIGNS = [*map(chr, range(32, 127)), *"\t\n\x7fàÿþßé价格龥一Гдая😀🙏🚀ü\xa0\u2028\u3000"]
wide = xgrammar.GrammarCompiler(xgrammar.TokenizerInfo([*SIGNS, "<end>"], stop_token_ids=[len(SIGNS)]), max_threads=1)


def replies(form):
    compiled = wide.compile_structural_tag(json.dumps(form)) if form["type"] == "structural_tag" else wide.compile_json_schema(json.dumps(form))
    for _ in range(40):
        matcher, out, bits = xgrammar.GrammarMatcher(compiled), "", torch.zeros((1, -(-(len(SIGNS) + 1) // 32)), dtype=torch.int32)
        while True:
            matcher.fill_next_token_bitmask(bits, 0)
            words = bits[0].numpy().view(np.uint32)
            free = [n for n in range(len(SIGNS) + 1) if words[n >> 5] >> (n & 31) & 1]
            if len(SIGNS) in free and dice.random() < 0.5 or free == [len(SIGNS)]:
                yield out
                break
            free = [n for n in free if n < len(SIGNS) and SIGNS[n] != " "] or free
            token = dice.choice([n for n in free if SIGNS[n] in ('"}' if len(out) > 60 else '"\\\t\n}')] * (dice.random() < 0.6) or free)
            assert matcher.accept_token(token) and len(out) < 1000
            out += SIGNS[token]


DIGIT, read = {**INTEGER, "minimum": 0, "maximum": 9}, 0
for pattern in ("^a[^]{1,6}b$", "^[^]+$", "^[^]*$", "^价格.{1,6}$", "^价格.*$", "^[^一-龥]+$", "^\\é.$", "^Grüße, .+$", "^[^😀]{1,5}$", "^\xa0.{1,3}$", "^\x7f?.{1,3}$"):
    word = {**STRING, "pattern": pattern}
    for schema in (word, {**OBJECT, "properties": {"a": word}, "required": ["a"], "additionalProperties": False}, {**OBJECT, "patternProperties": {pattern: DIGIT}, "additionalProperties": False}, {**OBJECT, "propertyNames": word, "additionalProperties": DIGIT}):
        for form in (schema, {"type": "structural_tag", "format": {"type": "tag", "begin": "<a>", "content": {"type": "json_schema", "json_schema": schema}, "end": "</a>"}}):
            for text in replies(settled(form, STRING_SUPPORTED_FORMATS)):
                try:
                    reply = json.loads(text.removeprefix("<a>").removesuffix("</a>"))
                except ValueError as error:
                    raise AssertionError(f"a reply under {pattern!r} in {form} cannot be read: {text!r}") from error
                for part in [reply] if isinstance(reply, str) else [reply["a"]] if "required" in schema else reply:
                    read += 1
                    assert re.search(pattern.replace("\\é", "é").replace("[^]", r"[\s\S]"), part), f"{part!r} is no text of {pattern!r}"
assert read > 1500, read
for pattern in ("^[à-ÿ]$", "^[^à-ÿ]$", "^[^一-龥]$", "^[а-я]$", "^[😀-🙏]$", "^[^😀-🙏]$", "^[\\é价]$", "^(?:价|[a-cß])$", "^\\é$", "^\\\\?é$", "^.\xa0?$", "^[^\u2028]$", "^[\t\x7fa]$"):
    before, after = grammar({**STRING, "pattern": pattern}), grammar({**STRING, "pattern": spelt(pattern)})
    for sign in SIGNS:
        assert takes(after, f'"{sign}"') == (takes(before, f'"{sign}"') and sign not in '"\\\t\n'), f"{pattern!r} takes {sign!r} otherwise than before"
print(f"ok   {len(BINDING)} keywords bind, {len(LOOSE)} schemas have something named that does not, and all {written} texts that vLLM's grammar wrote for {kept} random schemas are valid")
