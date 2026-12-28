from os.path import commonprefix
from time import monotonic

LATER = [-1]
QUIET = 3.0


class Side:
    def __init__(self, text, token=None):
        self.text, self.token = text, token


class Stream:
    def __init__(self, request, start, goal, wave):
        self.request, self.start, self.goal, self.told, self.asked, self.untold, self.held, self.offered, self.over, self.early, self.broken, self.rests, self.woken, self.heard, self.put_off, self.hopes, self.reached, self.wave = request, start, goal, [], 0, 0, {}, 0, False, 0, False, None, False, 0, 0, 0, 0, wave

    def waits(self):
        return self.request.status.name in ("WAITING", "PREEMPTED")

    def reaches(self, end):
        return self.broken or len(self.told) > end - self.start

    def planned(self, end):
        return self.broken or len(self.told) + self.request.num_output_placeholder_steps > end - self.start

    def reads(self, history, tokens):
        return len(history) + len(tokens) == self.start and self.request.prompt_token_ids == history + tokens

    def goes_on(self, history, tokens):
        begun = len(history) - self.start
        return begun >= 0 and (tokens == LATER or tokens == self.told[begun : begun + len(tokens)])

    def answers(self, text, first):
        whole = self.request.prompt_token_ids + self.told
        same = len(commonprefix([whole, text]))
        return [whole[n] if self.start <= n <= same and n < len(whole) else None for n in range(first, len(text))]

    def ahead(self, end):
        return self.told[end - self.start + 1 :]

    def ended(self):
        return self.rests is None and not self.woken and not self.untold and self.reaches(self.goal) and (self.over or monotonic() - self.heard >= QUIET)

    def chosen(self, first, last):
        return self.told[first - self.start : last - self.start + 1]
