import json
import os
import re
import sys
from pathlib import Path

from .forms import read_forms
from .handed import LARGEST_NUMBER, other_steps
from .judge import NOT_KNOWN
from .standing import Shelf


class Refused(Exception):
    def __init__(self, reasons):
        self.reasons = [{"name": name, "why": why} for name, why in reasons]


def shown(value):
    return json.dumps(value, ensure_ascii=False)


def read_choices(text):
    twice = []

    def entries(pairs):
        names = [name for name, _ in pairs]
        twice.extend(sorted({name for name in names if names.count(name) > 1}))
        return dict(pairs)

    try:
        given = json.loads(text, object_pairs_hook=entries)
    except ValueError:
        given = None
    if not isinstance(given, dict):
        raise Refused([("", "the choices have to be one JSON object, a name to its value")])
    if twice:
        raise Refused([(name, "is given more than once") for name in twice])
    return given


class Candidate:
    def __init__(self, domains, given, allowed=()):
        self.entries, self.ties, self.steps = domains["parameters"], domains["ties"], domains["template"]
        self.meaning = domains.get("meaning", {})
        self.given, self.allowed = given, allowed
        reasons = [(name, why) for name in given for why in [self.against(name)] if why]
        reasons += [(name, "has no default and has to be named") for name, entry in self.entries.items()
                    if "default" not in entry and name not in given and self.counts(name)]
        reasons += filter(None, map(self.against_tie, self.ties))
        if reasons:
            raise Refused(reasons)
        self.choices = {name: self.value(name) for name in self.entries if self.counts(name)}

    def value(self, name):
        return self.given[name] if name in self.given else self.entries[name].get("default")

    def holds(self, when):
        return all(self.counts(place) and self.value(place) in choices for place, choices in when.items())

    def counts(self, name):
        return self.holds(self.entries[name].get("when", {}))

    def missing(self, name):
        for place, choices in self.entries[name].get("when", {}).items():
            if self.value(place) in choices:
                yield from self.missing(place)
            else:
                yield f"{place} is {self.value(place)} and would have to be {' or '.join(choices)}"

    def against(self, name):
        if name not in self.entries:
            return "is not a name that domains prints"
        if not self.counts(name):
            return "does not count: " + ", ".join(self.missing(name))
        entry, value = self.entries[name], self.given[name]
        if entry["kind"] == "str":
            return self.against_part(name, entry, value)
        if type(value) is not int or value < 0:
            return f"{shown(value)} is not a whole number written in digits"
        if "choices" in entry:
            return None if value in entry["choices"] else f"{value} is none of {', '.join(map(str, entry['choices']))}"
        return None if entry["min"] <= value <= entry["max"] else f"{value} is not from {entry['min']} to {entry['max']}"

    def against_part(self, name, entry, value):
        if value not in entry["choices"]:
            return f"{shown(value)} is none of {', '.join(entry['choices'])}"
        if value == entry["default"] or f"{name}={value}" in self.allowed:
            return None
        if "unshown" not in entry:
            return f"{value} is not known to keep clients apart: domains does not say"
        lacking = entry["unshown"].get(value)
        return f"{value} is not shown to keep clients apart: {', '.join(lacking)}" if lacking else None

    def against_tie(self, tie):
        names, rows = tie["names"], tie["only"]
        if not all(map(self.counts, names)) or [self.value(name) for name in names] in rows:
            return None
        first = next((name for name in names if name in self.given), names[0])
        return first, f"{', '.join(names)} go only together, as {' or '.join(' '.join(map(str, row)) for row in rows)}"

    def remarks(self):
        for place, value in self.choices.items():
            entry = self.entries[place]
            if entry["kind"] == "str" and value != entry["default"]:
                yield from self.without_order(f"{place}={value}", entry.get("unordered", {}).get(value, []))
                yield from self.filled_in(f"{place}={value}")

    def without_order(self, choice, lacking):
        if lacking == NOT_KNOWN:
            yield f"{choice}: not known whom it puts first, since EVOLVE did not answer"
            return
        for meaning in dict.fromkeys(self.meaning.get(name, "") for name in lacking):
            names = ", ".join(name for name in lacking if self.meaning.get(name, "") == meaning)
            yield f"{choice}: {meaning} (it lacks {names})" if meaning else f"{choice} lacks {names}"

    def filled_in(self, choice):
        unnamed = [f"{name.removeprefix(choice + '.')} {value}" for name, value in self.choices.items()
                   if name.startswith(choice + ".") and name not in self.given]
        if unnamed:
            yield f"{choice}: these were not named and are only the first values listed for it, which nobody recommends: {', '.join(unnamed)}"

    def term(self, name):
        entry, value = self.entries[name], self.choices[name]
        if "terms" not in entry:
            return str(value)
        today = entry["default"]
        stays = value != today and value in entry.get("round", [])
        return self.filled(entry["terms"][value], self.filled(entry["terms"][today]) if stays else "")

    def filled(self, text, here=""):
        return re.sub(r"\{([^}]*)\}", lambda found: here if found[1] == "here" else self.term(found[1]), text)

    def log(self):
        return "".join(["(log\n", *(f"  {self.filled(step['step'])}\n" for step in self.steps if self.holds(step.get("when", {}))), ")\n"])

    def numbers_for(self, engine):
        steps = read_forms(self.log())[0][1:]
        engines = [step[2] for step in steps if step[0] == "bind"]
        if len(engines) != 1 or other_steps(steps) != engine.others:
            return None
        numbers = engine.numbers_of(engines[0])
        return numbers if numbers is not None and max(numbers.values()) <= LARGEST_NUMBER else None


def main():
    given, domains, out, *place = map(Path, sys.argv[1:])
    offered = json.loads(domains.read_text())
    try:
        candidate = Candidate(offered, read_choices(given.read_text()), os.environ.get("ALLOW", "").split())
    except Refused as refused:
        print(json.dumps({"refused": refused.reasons}, ensure_ascii=False, separators=(",", ":")))
        sys.exit(3)
    (out / "choices").write_text(json.dumps(candidate.choices, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n")
    (out / "log").write_text(candidate.log())
    (out / "remarks").write_text(json.dumps(list(candidate.remarks()), ensure_ascii=False) + "\n")
    if place:
        shelf = Shelf(*place)
        for end, one in (("", candidate), ("_before", Candidate(offered, {}))):
            found = shelf.for_candidate(one)
            if found:
                standing, numbers = found
                (out / f"standing{end}").write_text(f"{standing.folder}\n")
                (out / f"numbers{end}").write_text(json.dumps(numbers) + "\n")


if __name__ == "__main__":
    main()
