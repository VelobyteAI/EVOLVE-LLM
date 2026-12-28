import contextlib
import io
import sys
from array import array
from os.path import abspath, dirname

here = dirname(abspath(__file__))
sys.path.insert(0, f"{here}/../process")
import serve

ROWS, LENGTH, VOCABULARY, SECRET = 4, 16, 1000, 777
LATER, FAILED = serve.LATER, serve.FAILED
START = (0, 0, 0, 0, 1, [SECRET, SECRET])


def play(calls, wrong=None):
    told, errors = [], io.StringIO()

    def forward(mode, moves, rows):
        if wrong and any(history for _, history, *_ in rows):
            return [wrong[0] for _ in rows]
        return [[SECRET] * want for *_, want, _ in rows]

    lines = serve.Sequences(forward, (ROWS, LENGTH, VOCABULARY), 64, lambda raised, words: told.append(list(words)))
    with contextlib.redirect_stderr(errors):
        for entries in calls:
            batch = [word for sequence, source, keep, draw, want, tokens in entries for word in (sequence, source, keep, len(tokens), draw, want, *tokens)]
            lines.step(0, array("I", [*batch, FAILED]))
        lines.finish()
    return told, errors.getvalue().splitlines()


CASES = {
    "there are 4 sequences": [[(4, 4, 0, 0, 1, [1])]],
    "it keeps 3 of sequence 0, which has 2 tokens": [[START], [(0, 0, 3, 0, 1, [1])]],
    "it keeps 2 of sequence 1, which has 0 tokens": [[START], [(1, 1, 2, 0, 1, [1])]],
    "it would have 17 tokens of at most 16": [[(0, 0, 0, 0, 1, [1] * 17)]],
    "it wants 3 answers and draws 0 with 2 tokens": [[(0, 0, 0, 0, 3, [1, 1])]],
    "it names the answer after 5 tokens of sequence 0, which has 2 tokens and 3 answers": [[START], [(0, 0, 2, 0, 1, [LATER + 5])]],
    "it names the answer after 1 tokens of sequence 0, which has 2 tokens and 3 answers, that one unknown": [[START], [(0, 0, 1, 0, 1, [LATER + 1])]],
    "it has a token outside the vocabulary": [[(0, 0, 0, 0, 1, [VOCABULARY])]],
}
PLANTED = {"the model gave it no answer": None, "2 of 1 answers came": [SECRET, SECRET]}
GOES_ON = [[START], [(0, 0, 2, 0, 1, [1])]]

for why, calls in CASES.items():
    told, said = play(calls)
    assert told[-1] and set(told[-1]) == {FAILED}, f"{why}: the entry is answered"
    assert len(said) == 1 and said[0].endswith(f"fails: {why}"), f"{why}: {said}"
for why, answer in PLANTED.items():
    told, said = play(GOES_ON, [answer])
    assert told[-1] == [FAILED] and len(said) == 1 and said[0].endswith(f"fails: {why}"), f"{why}: {said}"
told, said = play([*GOES_ON, [(0, 0, 3, 0, 1, [1])]], [None])
assert said[-1].endswith("it keeps 3 of sequence 0, which has 0 tokens since it was lost"), said
told, said = play(GOES_ON)
assert not said and FAILED not in told[-1], "a sound entry is reported"
assert not any(str(SECRET) in line for why, calls in CASES.items() for line in play(calls)[1]), "a token is told"
print(f"ok   {len(CASES) + len(PLANTED) + 1} reasons for which an entry fails are told, without a token")
