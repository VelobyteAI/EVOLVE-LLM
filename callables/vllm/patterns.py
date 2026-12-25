from zod import PAIRS

DATA = {"enum", "const", "default", "examples"}
NAMES = {"properties", "patternProperties", "$defs", "definitions", "dependentSchemas"}
ESCAPES = set("dDwWsSnrtfv/.^$*+?()[]{}|\\-")


def held(pattern):
    if not isinstance(pattern, str):
        return False
    at, depth, inside, starts = 0, 0, False, True
    while at < len(pattern):
        sign, follows = pattern[at], pattern[at + 1 : at + 2]
        if sign == "\\":
            size = {"x": 2, "u": 4}.get(follows, 0)
            digits = pattern[at + 2 : at + 2 + size]
            if follows not in ESCAPES and not (size and len(digits) == size and all(digit in "0123456789abcdefABCDEF" for digit in digits)):
                return False
            at += 1 + size
        elif inside:
            inside = sign != "]"
        elif sign == "[":
            inside = True
        elif sign == "(":
            depth += 1
            if follows == "?" and pattern[at + 2 : at + 3] != ":":
                return False
        elif sign == ")":
            depth -= 1
        elif sign == "^" and (depth or not starts) or sign == "$" and (depth or follows not in ("", "|")):
            return False
        at, starts = at + 1, sign == "|" and not inside and not depth
    return True


def settled(schema, formats, named=False):
    if isinstance(schema, list):
        return [settled(part, formats) for part in schema]
    if not isinstance(schema, dict):
        return schema
    if named:
        return {name: settled(part, formats) for name, part in schema.items()}
    made = {name: value if name in DATA else settled(value, formats, name in NAMES) for name, value in schema.items()}
    kinds, form, pattern = schema.get("type"), schema.get("format"), schema.get("pattern")
    text = kinds == "string" or isinstance(kinds, list) and "string" in kinds
    if text and isinstance(form, str) and isinstance(pattern, str) and ((form, pattern) in PAIRS if form in formats else held(pattern)):
        del made["format"]
    return made
