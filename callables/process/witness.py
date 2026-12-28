"""Counts the tokens that an engine guessed: those it put into a call although the callable was asked for the token at that place and had not told it that one.

It keeps what comes in and what goes out, and reads it only when the session is over, so that nothing waits for it.
A token of a prompt stands where nobody asked for a choice, so it is no guess. Neither is a name for a choice still to come.
"""
import json

FAILED, AGAIN, LATER = 0xFFFFFFFF, 0xFFFFFFFE, 0x80000000
WHOLE = (1 << 61) - 1


def onward(mark, token):
    return (mark * 1000003 + token + 1) % WHOLE


def entries_of(batch):
    place, entries = 0, []
    while place < len(batch) and batch[place] != FAILED:
        sequence, source, keep, count, draw, want = batch[place : place + 6]
        place += 6 + count
        entries.append((sequence, source, keep, batch[place - count : place], draw, want))
    return entries


class Witness:
    def __init__(self):
        self.events = []

    def came(self, batch):
        self.events.append((True, batch))

    def told(self, words):
        self.events.append((False, words))

    def count(self):
        answers = [(at, words) for at, (came, words) in enumerate(self.events) if not came]
        texts, choices, guesses, first, call = {}, {}, 0, None, 0
        for now, (came, batch) in enumerate(self.events):
            if not came:
                continue
            when, words = answers[call] if call < len(answers) else (len(self.events), ())
            call += 1
            before, place = dict(texts), 0
            for sequence, source, keep, tokens, draw, want in entries_of(batch):
                if not tokens:
                    texts.pop(sequence, None)
                    continue
                answer, place = words[place : place + want], place + want
                asked = want - draw
                marks = before.get(source, [0])[: keep + 1]
                for at, token in enumerate(tokens):
                    mark, known = marks[-1], None
                    if LATER <= token < AGAIN:
                        base = before.get(source, [0])
                        spot = token - LATER
                        token = next(iter(choices.get(base[spot], {})), 0) if spot < len(base) else 0
                    else:
                        known = choices.get(mark)
                        here = at > len(tokens) - asked
                        if (here or known is not None) and not (known and known.get(token, now) < now):
                            guesses += 1
                            first = first or call
                    marks.append(onward(mark, token))
                begin = len(marks) - asked
                for turn in range(want):
                    chosen = answer[turn] if turn < len(answer) else FAILED
                    if turn >= asked and marks:
                        marks.append(onward(marks[-1], answer[turn - 1] if turn - 1 < len(answer) else 0))
                    there = choices.setdefault(marks[begin + turn], {})
                    if chosen < AGAIN:
                        there.setdefault(chosen, when)
                texts[sequence] = marks
        return dict(calls=call, guessed=guesses, first_in_call=first)


def written(path, witness):
    with open(path, "a") as file:
        file.write(json.dumps(witness.count()) + "\n")
