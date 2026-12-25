import json
from collections import Counter

from .direction import meanings
from .forms import short_name, write

NEEDS_A_WORKER, NEEDS_NONE = {"build": True}, {"build": False}


def document(log, parameters, ties, template, meaning={}):
    entries = [f"    {json.dumps(name)}: {json.dumps(body)}" for name, body in parameters]
    ties, steps = ([f"    {json.dumps(line)}" for line in lines] for lines in (ties, template))
    return (f'{{"log": {json.dumps(log)},\n "parameters": {{\n' + ",\n".join(entries) + '},\n "ties": [\n'
            + ",\n".join(ties) + '],\n "template": [\n' + ",\n".join(steps) + f'],\n "meaning": {json.dumps(meaning)}}}')


def number_entry(number):
    offer, default = number.offer, number.default
    kept = {"default": int(default)} if default is not None else {}
    if offer.bounds and (default is None or offer.bounds[0] <= int(default) <= offer.bounds[1]):
        listed = {"values": list(map(int, offer.values))} if offer.values else {}
        return {"kind": "int", "min": offer.bounds[0], "max": offer.bounds[1]} | kept | listed
    if default is not None:
        offer.list_value(default)
    return {"kind": "int", "choices": list(map(int, offer.values))} | kept


class Json:
    def __init__(self, domains, log, left_open):
        self.left_open = left_open
        self.domains, self.selection, self.log = domains, domains.selection, log
        own = [number for choices in domains.choices.values() for choice in choices for number in choice.numbers]
        self.known = {*domains.numbers, *domains.choices, *(number.name for number in own), "here"}

    def text(self):
        return document(self.log, self.parameters(), self.ties(), self.template(), meanings(self.domains.unordered))

    def parameters(self):
        found = [entry for hole in self.selection.holes for entry in self.entries(hole)]
        names = [name for name, _ in found]
        twice = [name for name, times in Counter(names).items() if times > 1]
        if twice:
            raise SystemExit("two things have the same name: " + ", ".join(twice))
        return found

    def entries(self, hole):
        if hole.name in self.domains.numbers:
            yield hole.name, number_entry(self.domains.numbers[hole.name]) | self.cost(hole) | self.when(hole.when)
        if hole.name in self.domains.choices:
            yield hole.name, self.place(hole) | NEEDS_A_WORKER | self.when(hole.when)
            for choice in self.domains.choices[hole.name]:
                for number in choice.numbers:
                    yield number.name, number_entry(number) | {"when": {hole.name: [choice.name]}}

    def cost(self, hole):
        return NEEDS_NONE if hole.name in self.left_open else {}

    def place(self, hole):
        choices, today = self.domains.choices[hole.name], short_name(hole.today)
        kept = [choice.name for choice in choices if choice.keeps_today]
        terms = {today: self.settled(hole.spelled)} | {choice.name: self.settled(choice.spelled) for choice in choices}
        return ({"kind": "str", "choices": [today, *(choice.name for choice in choices)], "default": today}
                | ({"round": kept} if kept else {})
                | {"terms": {name: write(term) for name, term in terms.items()}, "unshown": self.domains.unshown[hole.name],
                   "unordered": self.domains.unordered[hole.name]})

    def settled(self, term):
        if not isinstance(term, str):
            return tuple(map(self.settled, term))
        if term.startswith("{") and term[1:-1] not in self.known:
            return self.settled(self.selection.by_name[term[1:-1]].spelled)
        return term

    def when(self, when):
        while when and when[0] not in self.domains.choices:
            when = self.selection.by_name[when[0]].when
        if not when:
            return {}
        place, today = when
        return {"when": {place: [today, *(choice.name for choice in self.domains.choices[place] if choice.keeps_today)]}}

    def ties(self):
        for choices in self.domains.choices.values():
            for choice in choices:
                if choice.rows and sum(not number.offer.bounds for number in choice.numbers) > 1:
                    yield {"names": [number.name for number in choice.numbers],
                           "only": [[int(row[number.column]) for number in choice.numbers] for row in choice.rows]}

    def template(self):
        for step, when in self.selection.template:
            yield {"step": write(self.settled(step))} | self.when(when)
