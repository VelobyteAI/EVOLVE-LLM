import json
import re

import xgrammar

TOKEN = re.compile(r'\s+|(?P<text>"(?:\\.|[^"\\])*")|(?P<sign>\[(?:\\.|[^\]\\])*\])|(?P<times>\{\d+(?:, ?-?\d+)?\})|(?P<mark>[()|*+?])|(?P<name>\w+)')
ENDLESS = 10**6


def words(line):
    at, found = 0, []
    while at < len(line):
        token = TOKEN.match(line, at)
        if not token:
            raise ValueError(f"a grammar in another form: {line[at:]!r}")
        at = token.end()
        token.lastgroup and found.append((token.lastgroup, token.group()))
    return found


def span(tokens, known):
    def either():
        least, most = one()
        while tokens and tokens[0][1] == "|":
            tokens.pop(0)
            low, high = one()
            least, most = min(least, low), max(most, high)
        return least, most

    def one():
        least = most = 0
        while tokens and tokens[0][1] not in ("|", ")"):
            kind, text = tokens.pop(0)
            if text == "(":
                low, high = either()
                tokens.pop(0)
            elif kind == "text":
                low = high = len(re.sub(r"\\.", "x", text[1:-1].replace(r"\\", "")))
            else:
                low, high = (1, 1) if kind == "sign" else known[text]
            if tokens and tokens[0][0] == "times" or tokens and tokens[0][1] in ("*", "+", "?"):
                mark = tokens.pop(0)[1]
                fewest, _, last = mark.strip("{}").partition(",") if mark[0] == "{" else {"*": ("0", ",", "-1"), "+": ("1", ",", "-1"), "?": ("0", ",", "1")}[mark]
                times = int(last or fewest)
                low, high = low * int(fewest), high * (ENDLESS if times < 0 else times)
            least, most = least + low, most + high
        return least, min(most, ENDLESS)

    return either()


def spans(schema):
    rules = dict(re.split(r" \(=\(", line)[0].split(" ::= ", 1) for line in str(xgrammar.Grammar.from_json_schema(json.dumps(schema))).splitlines() if " ::= " in line)
    rules, known, rounds = {name: words(line) for name, line in rules.items()}, dict.fromkeys(rules, (ENDLESS, 0)), 0
    while True:
        found = {name: span(list(line), known) for name, line in rules.items()}
        if found == known:
            return known["root"][0] - 2, known["root"][1] - 2 if known["root"][1] < ENDLESS else None
        rounds += 1
        known = {name: (least, ENDLESS if rounds > len(rules) and most > known[name][1] else most) for name, (least, most) in found.items()}
