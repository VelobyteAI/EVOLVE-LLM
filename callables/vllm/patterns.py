import re

DATA = {"enum", "const", "default", "examples"}
NAMES = {"properties", "patternProperties", "$defs", "definitions", "dependentSchemas"}
PLAIN = ("x", "7", "a b", "-", "abc", "2020")
ESCAPES = set("dDwWsSnrtfv/.^$*+?()[]{}|\\-")


def held(pattern):
    if not isinstance(pattern, str):
        return False
    at, depth, inside, starts = 0, 0, False, True
    while at < len(pattern):
        sign, rest = pattern[at], pattern[at + 1 :]
        if sign == "\\":
            size = {"x": 2, "u": 4}.get(rest[:1], 0)
            if rest[:1] not in ESCAPES and not (size and len(rest) > size and all(digit in "0123456789abcdefABCDEF" for digit in rest[1 : 1 + size])):
                return False
            at += 1 + size
        elif inside:
            inside = sign != "]"
        elif sign == "[":
            inside = True
        elif sign == "(":
            depth += 1
            if rest.startswith("?") and not rest.startswith("?:"):
                return False
        elif sign == ")":
            depth -= 1
        elif sign == "^" and (depth or not starts) or sign == "$" and (depth or rest and rest[0] != "|"):
            return False
        at, starts = at + 1, sign == "|" and not inside and not depth
    return True


def narrow(pattern):
    try:
        return held(pattern) and pattern[:1] == "^" and pattern[-1:] == "$" and not any(re.search(pattern, text) for text in PLAIN)
    except re.error:
        return False


def settled(schema, formats, named=False):
    if isinstance(schema, list):
        return [settled(part, formats) for part in schema]
    if not isinstance(schema, dict):
        return schema
    if named:
        return {name: settled(part, formats) for name, part in schema.items()}
    made = {name: value if name in DATA else settled(value, formats, name in NAMES) for name, value in schema.items()}
    kinds, form, pattern = schema.get("type"), schema.get("format"), schema.get("pattern")
    if (kinds == "string" or isinstance(kinds, list) and "string" in kinds) and isinstance(form, str) and (narrow(pattern) if form in formats else held(pattern)):
        del made["format"]
    return made
