import re

from zod import PAIRS

DATA = {"enum", "const", "default", "examples"}
INSTEAD = {"$ref", "anyOf", "oneOf", "allOf", "enum", "const"}
NAMES = {"properties", "patternProperties", "$defs", "definitions", "dependentSchemas"}
SPANS = {
    "date": (10, 10), "date-time": (20, None), "duration": (3, None), "email": (3, None), "hostname": (1, None), "ipv4": (7, 15), "ipv6": (2, 39), "json-pointer": (0, None),
    "relative-json-pointer": (1, None), "time": (9, None), "uri": (2, None), "uri-reference": (0, None), "uri-template": (0, None), "uuid": (36, 36),
}
ESCAPES = set("dDwWsSnrtfv/.^$*+?()[]{}|\\-")
LONG = re.compile(r"u\{[0-9a-fA-F]{1,6}\}")
ONE = r"\\u\{[0-9a-fA-F]+\}|\\u[0-9a-fA-F]{4}|\\x[0-9a-fA-F]{2}|\\."
SIGNS = re.compile(rf"{ONE}|.", re.S)
TOKENS = re.compile(rf"\[\^?(?:\\.|[^\]\\])*\]|{ONE}|\(\?:|\{{\s*\d+\s*(?:,\s*\d*\s*)?\}}|.", re.S)
REPEATS = re.compile(r"[*+?]|\{\s*(\d+).*\}", re.S)
SETS = re.compile(r"\\.|\[\^\]|\[(?:\\.|[^\]\\])*+\]?", re.S)
ANYTHING = re.compile(r"\^?(?:\[\^\]|\[\\s\\S\]|\[\\S\\s\])\*\$?")
SPELT = re.compile(r"(\\[ -~])|\\?([^ -~\0\ud800-\udfff])")


def held(pattern):
    if not isinstance(pattern, str):
        return False
    at, depth, inside, starts = 0, 0, False, True
    while at < len(pattern):
        sign, follows = pattern[at], pattern[at + 1 : at + 2]
        if sign == "\\":
            long = LONG.match(pattern, at + 1)
            if long:
                at, starts = long.end(), False
                continue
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


def walk(schema, mend, named=False):
    if isinstance(schema, list):
        return [walk(part, mend) for part in schema]
    if not isinstance(schema, dict):
        return schema
    if named:
        return {name: walk(part, mend) for name, part in schema.items()}
    return mend({name: value if name in DATA else walk(value, mend, name in NAMES) for name, value in schema.items()})


def without(schema, *names):
    return {name: value for name, value in schema.items() if name not in names}


def sign(spelling):
    code = spelling[1:].strip("ux{}")
    return chr(int(code, 16)) if spelling[0] == "\\" and spelling[1] in "ux" else {"n": "\n", "t": "\t", "r": "\r", "f": "\f", "v": "\v"}.get(spelling[1:], spelling[-1])


def plain(first, last):
    return any(chr(code) not in '"\\' for code in range(max(32, ord(first)), min(ord(last), max(32, ord(first)) + 2) + 1))


def roomy(inside):
    parts = SIGNS.findall(inside)[::-1]
    while parts:
        first = last = parts.pop()
        if first[0] == "\\" and first[1] in "dDwWsS":
            return True
        if parts[-1:] == ["-"] and len(parts) > 1 and not (parts[-2][0] == "\\" and parts[-2][1] in "dDwWsS"):
            parts.pop()
            last = parts.pop()
        if plain(sign(first), sign(last)):
            return True
    return False


def readable(pattern):
    groups, last, repeated = [[False, True]], True, False
    for part in TOKENS.findall(pattern):
        least = REPEATS.fullmatch(part)
        if least:
            last, repeated = last or not repeated and (part in "*?" or part[0] == "{" and int(least[1]) == 0), not repeated
            continue
        repeated = False
        if part[0] == "(":
            groups[-1][1] &= last
            groups.append([False, True])
            last = True
        elif part in ")|":
            some, all_so_far = groups.pop()
            some, last = some or all_so_far and last, True
            if part == "|":
                groups.append([some, True])
            else:
                last = some
        elif part not in "^$":
            groups[-1][1] &= last
            last = part[:2] == "[^" or roomy(part[1:-1]) if part[0] == "[" else part[0] == "\\" and part[1:] in set("dDwWsS") or part == "." or plain(sign(part), sign(part))
    some, all_so_far = groups[0]
    return some or all_so_far and last


def spelt(pattern):
    pattern = SETS.sub(lambda found: r"[\s\S]" if found[0] == "[^]" else found[0], pattern)
    return SPELT.sub(lambda found: found[1] or (f"\\u{ord(found[2]):04x}" if ord(found[2]) < 0x10000 else f"\\u{{{ord(found[2]):x}}}"), pattern)


def textual(schema):
    kinds = schema.get("type")
    return kinds == "string" or isinstance(kinds, list) and "string" in kinds


def guarded(schema):
    pattern, table = schema.get("pattern"), schema.get("patternProperties")
    if isinstance(pattern, str) and textual(schema) and ANYTHING.fullmatch(pattern):
        schema = without(schema, "pattern")
    elif isinstance(pattern, str) and schema.get("type") != "regex":
        schema = {**schema, "pattern": spelt(pattern)}
    if isinstance(table, dict) and len(names := {spelt(name): part for name, part in table.items()}) == len(table):
        schema = {**schema, "patternProperties": names}
    return schema


def implied(schema):
    least, most = SPANS.get(schema["format"], (0, None))
    low, high = schema.get("minLength"), schema.get("maxLength")
    return [name for name, holds in (("minLength", type(low) is int and 0 <= low <= least), ("maxLength", type(high) is int and most is not None and high >= most)) if holds]


def settled(schema, formats, lengths=False, lost=None):
    def mend(schema):
        form, pattern = schema.get("format"), schema.get("pattern")
        if not textual(schema) or not isinstance(form, str) or not INSTEAD.isdisjoint(schema):
            return schema
        if lengths:
            schema = without(schema, *implied(schema))
        if not isinstance(pattern, str) or not ((form, pattern) in PAIRS if form in formats else held(pattern)):
            return schema
        if form not in formats and lost is not None:
            lost.add("a format that vLLM does not know")
        return without(schema, "format")

    return walk(schema, lambda schema: guarded(mend(schema)))
