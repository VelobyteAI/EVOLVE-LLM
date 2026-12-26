class Unanswered:
    def __init__(self, schemas, unusable, spelled, choose):
        self.schemas, self.unusable, self.spelled, self.choose = schemas, unusable, spelled, choose
        self.gone, self.lasts, self.waiting = set(), {}, []

    def anew(self, sequences):
        self.gone.difference_update(sequences)

    def settle(self):
        while self.waiting:
            self.choose(*self.waiting.pop().masks())

    def call(self, rows, moved):
        verdicts, shaped = {}, []
        for sequence, history, tokens, want, words in rows if self.schemas else ():
            begun = self.schemas.begin(sequence, dict(self.spelled(words)), history, tokens) if words else None
            if want and begun in (False, self.unusable):
                verdicts[str(sequence)] = None if begun is self.unusable else False
            elif want and begun:
                start = min(begun[1].begins, len(history))
                shaped.append((sequence, begun, start, history[start:] + tokens, want))
        self.anew([*moved, *(sequence for sequence, history, *_ in rows if not history)])
        verdicts.update((str(sequence), None) for sequence, *_ in rows if sequence in self.gone)
        lost = {int(name) for name, verdict in verdicts.items() if verdict is None}
        self.gone.update(lost)
        return Call(self, rows, lost, [row for row in shaped if row[0] not in lost], {name: verdict for name, verdict in verdicts.items() if verdict is not None})


class Call:
    def __init__(self, owner, rows, lost, shaped, verdicts):
        self.owner, self.count, self.lost, self.shaped, self.verdicts = owner, len(rows), lost, shaped, verdicts
        self.places = [place for place, row in enumerate(rows) if row[0] not in lost]
        self.rows = [rows[place] for place in self.places]
        self.open = any(tokens[-1] == -1 for *_, tokens, _ in shaped)
        self.others = len(shaped) + len(verdicts) < len(self.rows)

    def masks(self):
        lasts = self.owner.lasts
        ready = [(s, begun, start, tokens[:-1] + [lasts[s]] if tokens[-1] == -1 else tokens, want) for s, begun, start, tokens, want in self.shaped
                 if tokens[-1] != -1 or lasts.get(s) is not None]
        bits, firsts, late = self.owner.schemas.mask(ready, self.others) if ready else (None, {}, {})
        self.verdicts.update({str(s): False for s, *_ in self.shaped if s not in firsts}, **{str(s): verdict for s, verdict in late.items()})
        return bits, {str(sequence): first for sequence, first in firsts.items()}

    def wait(self):
        self.owner.waiting.append(self)

    def settle(self):
        if self.owner.waiting and self.owner.waiting[-1] is self:
            self.owner.settle()

    def told(self, own):
        told = {name: self.verdicts.get(name, answer) for name, answer in own.items()}
        told.update((name, verdict.judge(own[name])) for name, verdict in told.items() if hasattr(verdict, "judge"))
        self.owner.lasts.update((int(name), told[name][-1] if told[name] else None) for name, answer in own.items() if answer)
        return list(told.values())

    def whole(self, call):
        if not self.lost:
            return call

        def read():
            answers = call()
            if answers is not None:
                read.guesses, whole = {self.places[row]: guess for row, guess in call.guesses.items()}, [None] * self.count
                for place, answer in zip(self.places, answers, strict=True):
                    whole[place] = answer
                return whole

        return read
