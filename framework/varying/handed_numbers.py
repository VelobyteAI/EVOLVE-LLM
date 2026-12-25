from .choices import Number
from .document import NEEDS_NONE, document, number_entry
from .forms import write
from .handed import LARGEST_NUMBER


def handed_document(engine, today, log):
    handed = zip(engine.inputs, handed_numbers(engine, today))
    parameters = [(number.name, number_entry(number) | {"input": given} | NEEDS_NONE) for given, number in handed]
    return document(log, parameters, [], [{"step": write(step)} for step in engine.steps])


def handed_numbers(engine, today):
    selection = today.selection()
    values = {hole.name: hole.today for hole in selection.holes if hole.is_number}
    today.steps = [(*step[:2], engine.with_numbers(values)) if step[0] == "bind" else step for step in today.steps]
    selection, names = today.selection(), engine.names()
    selection.holes = [hole for hole in selection.holes if hole.name in names]
    numbers = {hole.name: handed_number(hole, answer) for hole, answer in today.answers_for(selection)}
    return [numbers[name] for name in names]


def handed_number(hole, answer):
    offer, _ = answer.about("here")
    offer.values = sorted((value for value in offer.values if int(value) <= LARGEST_NUMBER), key=int)
    if offer.bounds:
        offer.bounds = offer.bounds[0], min(offer.bounds[1], LARGEST_NUMBER)
    return Number(hole.name, 0, offer, hole.today)
