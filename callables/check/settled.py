import sys
from os.path import abspath, dirname

sys.path.insert(0, f"{dirname(abspath(__file__))}/../vllm")
from patterns import held, settled

EMAIL = r"^(?:[A-Za-z0-9_'+\-]+\.)*[A-Za-z0-9_'+\-]*[A-Za-z0-9_+-]@(?:[A-Za-z0-9][A-Za-z0-9\-]*\.)+[A-Za-z]{2,}$"
FORMATS = {"email", "date"}
BOTH = {"type": "string", "format": "email", "pattern": EMAIL}
ALONE = {"type": "string", "pattern": EMAIL}
for schema, wanted in [
    (BOTH, ALONE),
    ({**BOTH, "type": ["string", "null"]}, {**ALONE, "type": ["string", "null"]}),
    ({"type": "object", "properties": {"format": BOTH, "pattern": {"type": "integer"}}, "$defs": {"a": BOTH}}, {"type": "object", "properties": {"format": ALONE, "pattern": {"type": "integer"}}, "$defs": {"a": ALONE}}),
    ({"anyOf": [BOTH, {"type": "array", "items": BOTH, "prefixItems": [BOTH]}]}, {"anyOf": [ALONE, {"type": "array", "items": ALONE, "prefixItems": [ALONE]}]}),
    ({"type": "string", "format": "starts_with", "pattern": "^ab.*"}, {"type": "string", "pattern": "^ab.*"}),
]:
    assert settled(schema, FORMATS) == wanted, f"{schema} becomes {settled(schema, FORMATS)}"
for schema in [{"type": "string", "format": "date"}, ALONE, {"format": "date", "pattern": EMAIL}, {"type": "integer", "format": "date", "pattern": EMAIL}, {"enum": [BOTH]}, {"const": BOTH, "default": BOTH, "examples": [BOTH]}, {"type": "regex", "pattern": "a"}, True, None,
               *({"type": "string", "format": "date", "pattern": loose} for loose in ("\\d{4}-", "^\\d{4}-", "-01$", ".+", "^.*$", "^[a-z]+$", "^\\d+$", "^\\S+$", "", "^(?!x)y$", "a^b", "(", 5))]:
    assert settled(schema, FORMATS) == schema, f"{schema} becomes {settled(schema, FORMATS)}, though its format is what holds the reply"
assert held("^a|b$") and held("^\\d{4}-\\d{2}$") and not any(map(held, ("^a(?=b)", "a\\|^b", "^(a$|b)c$", "^\\Aa$", None)))
print("ok   a pattern goes before the format beside it, unless it is a loose one")
