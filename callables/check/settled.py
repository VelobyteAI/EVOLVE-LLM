import sys
import time
from os.path import abspath, dirname

sys.path.insert(0, f"{dirname(abspath(__file__))}/../vllm")
from patterns import held, settled

EMAIL = r"^(?:[A-Za-z0-9_'+\-]+\.)*[A-Za-z0-9_'+\-]*[A-Za-z0-9_+-]@(?:[A-Za-z0-9][A-Za-z0-9\-]*\.)+[A-Za-z]{2,}$"
TIME = r"^(?:(?:\d\d[2468][048]|\d\d[13579][26]|\d\d0[48]|[02468][048]00|[13579][26]00)-02-29|\d{4}-(?:(?:0[13578]|1[02])-(?:0[1-9]|[12]\d|3[01])|(?:0[469]|11)-(?:0[1-9]|[12]\d|30)|(?:02)-(?:0[1-9]|1\d|2[0-8])))T(?:(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d\.\d{3}(?:Z|([+-](?:[01]\d|2[0-3]):[0-5]\d)))$"
FORMATS = {"email", "date", "ipv4", "uuid", "date-time"}
BOTH = {"type": "string", "format": "email", "pattern": EMAIL}
ALONE = {"type": "string", "pattern": EMAIL}
for schema, wanted in [
    (BOTH, ALONE),
    ({**BOTH, "type": ["string", "null"]}, {**ALONE, "type": ["string", "null"]}),
    ({"type": "object", "properties": {"format": BOTH, "pattern": {"type": "integer"}}, "$defs": {"a": BOTH}}, {"type": "object", "properties": {"format": ALONE, "pattern": {"type": "integer"}}, "$defs": {"a": ALONE}}),
    ({"anyOf": [BOTH, {"type": "array", "items": BOTH, "prefixItems": [BOTH]}]}, {"anyOf": [ALONE, {"type": "array", "items": ALONE, "prefixItems": [ALONE]}]}),
    ({"type": "string", "format": "date-time", "pattern": TIME}, {"type": "string", "pattern": TIME}),
    ({"type": "string", "format": "starts_with", "pattern": "^ab.*"}, {"type": "string", "pattern": "^ab.*"}),
]:
    assert settled(schema, FORMATS) == wanted, f"{schema} becomes {settled(schema, FORMATS)}"
for schema in [{"type": "string", "format": "date"}, ALONE, {"format": "date", "pattern": EMAIL}, {"type": "integer", "format": "date", "pattern": EMAIL}, {"enum": [BOTH]}, {"const": BOTH, "default": BOTH, "examples": [BOTH]}, {"type": "regex", "pattern": "a"}, True, None,
               {"type": "string", "format": "email", "pattern": r"^\S+ \S+@\S+$"}, {"type": "string", "format": "email", "pattern": EMAIL + " "}, {"type": "string", "format": "uuid", "pattern": EMAIL}, {"type": "string", "format": "ipv4", "pattern": r"^\d+\.\d+\.\d+\.\d+$"},
               {"type": "string", "format": "starts_with", "pattern": ["^a"]}, {"type": "string", "format": "date", "pattern": "(a|a)*" * 40 + "b"},
               *({"type": "string", "format": "date", "pattern": other} for other in ("^\\d{4}-\\d{2}-\\d{2}$", ["^a"], "\\d{4}-", "^\\d{4}-", "-01$", ".+", "^.*$", "^[a-z]+$", "^\\d+$", "^\\S+$", "", "^(?!x)y$", "a^b", "(", 5))]:
    assert settled(schema, FORMATS) == schema, f"{schema} becomes {settled(schema, FORMATS)}, though its format is what holds the reply"
assert held("^a|b$") and held("^\\d{4}-\\d{2}$") and not any(map(held, ("^a(?=b)", "a\\|^b", "^(a$|b)c$", "^\\Aa$", "a\\", None, 5, ["^a"])))
DAY, SLUG = {"type": "string", "format": "date"}, {"type": "string", "format": "slug"}
for given, wanted in [
    ({**DAY, "minLength": 1}, DAY), ({**DAY, "minLength": 10, "maxLength": 10}, DAY), ({**DAY, "minLength": 0, "maxLength": 99}, DAY), ({**BOTH, "minLength": 1}, ALONE), ({**DAY, "type": ["string", "null"], "maxLength": 10}, {**DAY, "type": ["string", "null"]}),
    ({**DAY, "minLength": 1, "maxLength": 9}, {**DAY, "maxLength": 9}), ({**BOTH, "maxLength": 9}, {**ALONE, "maxLength": 9}), ({"properties": {"maxLength": {**DAY, "minLength": 1}}}, {"properties": {"maxLength": DAY}}),
    *((same, same) for same in ({**DAY, "minLength": 11}, {**DAY, "maxLength": 9}, {**DAY, "minLength": -1}, {**DAY, "minLength": True}, {**DAY, "minLength": 1.0}, {**DAY, "maxLength": "99"}, {**SLUG, "minLength": 1}, {"type": "string", "minLength": 1},
                                {"type": "string", "pattern": "^a+$", "minLength": 1}, {"format": "date", "minLength": 1}, {"enum": [{**DAY, "minLength": 1}]})),
]:
    assert settled(given, FORMATS, True) == wanted, f"{given} becomes {settled(given, FORMATS, True)}"
    assert settled(given, FORMATS).get("minLength") == given.get("minLength"), "a length goes where it should stay"
for given, wanted in (({**SLUG, "pattern": "^a$"}, 1), (SLUG, 0), (BOTH, 0), ({**SLUG, "pattern": "^(?=a)$"}, 0), ({**DAY, "minLength": 1}, 0)):
    lost = set()
    settled(given, FORMATS, True, lost)
    assert len(lost) == wanted and "slug" not in "".join(lost), f"{given}: {lost} is named"
begun = time.monotonic()
assert held("a" * 1_000_000) and time.monotonic() - begun < 10, "the time to read a pattern grows faster than its length"
print("ok   zod's own patterns go before the format beside them, and any other leaves the format in force")
