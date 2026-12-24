import json
from collections import Counter

from .forms import short_name, write

BUILT_IN = {"build": True}


class Json:
    def __init__(self, domains, log, handed):
        self.domains, self.selection, self.log, self.handed = domains, domains.selection, log, handed
        own = [number for choices in domains.choices.values() for choice in choices for number in choice.numbers]
        self.known = {*domains.numbers, *domains.choices, *(number.name for number in own), "here"}

    def text(self):
        parameters = [f"    {json.dumps(name)}: {json.dumps(body)}" for name, body in self.parameters()]
        ties = [f"    {json.dumps(tie)}" for tie in self.ties()]
        steps = [f"    {json.dumps(step)}" for step in self.template()]
        return (f'{{"log": {json.dumps(self.log)},\n "parameters": {{\n' + ",\n".join(parameters) + '},\n "ties": [\n'
                + ",\n".join(ties) + '],\n "template": [\n' + ",\n".join(steps) + "]}")

    def parameters(self):
        found = [(number.name, self.number(number) | {"input": given, "build": False}) for given, number in self.handed.items()]
        found += [entry for hole in self.selection.holes for entry in self.entries(hole)]
        names = [name for name, _ in found]
        twice = [name for name, times in Counter(names).items() if times > 1]
        if twice:
            raise SystemExit("two things have the same name: " + ", ".join(twice))
        return found

    def entries(self, hole):
        if hole.name in self.domains.numbers:
            yield hole.name, self.number(self.domains.numbers[hole.name]) | BUILT_IN | self.when(hole.when)
        if hole.name in self.domains.choices:
            yield hole.name, self.place(hole) | BUILT_IN | self.when(hole.when)
            for choice in self.domains.choices[hole.name]:
                for number in choice.numbers:
                    yield number.name, self.number(number) | BUILT_IN | {"when": {hole.name: [choice.name]}}

    def number(self, number):
        offer, default = number.offer, number.default
        kept = {"default": int(default)} if default is not None else {}
        if offer.bounds and (default is None or offer.bounds[0] <= int(default) <= offer.bounds[1]):
            listed = {"values": list(map(int, offer.values))} if offer.values else {}
            return {"kind": "int", "min": offer.bounds[0], "max": offer.bounds[1]} | kept | listed
        if default is not None:
            offer.list_value(default)
        return {"kind": "int", "choices": list(map(int, offer.values))} | kept

    def place(self, hole):
        choices, today = self.domains.choices[hole.name], short_name(hole.today)
        kept = [choice.name for choice in choices if choice.keeps_today]
        terms = {today: self.settled(hole.spelled)} | {choice.name: self.settled(choice.spelled) for choice in choices}
        return ({"kind": "str", "choices": [today, *(choice.name for choice in choices)], "default": today}
                | ({"round": kept} if kept else {})
                | {"terms": {name: write(term) for name, term in terms.items()}, "unshown": self.domains.unshown[hole.name]})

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
