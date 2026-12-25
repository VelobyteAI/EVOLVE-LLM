import json
import sys
from os.path import abspath, dirname
from types import SimpleNamespace as Made

here = dirname(abspath(__file__))
sys.path[:0] = [here, f"{here}/../vllm", f"{here}/../process"]
import engine

MENU = {"response_format": {"form": "anything", "state": "same"}, "reply_begins": {"form": [], "state": "same"}}
late, asked, chosen = {}, [], []


class Schemas:
    def __init__(self, *_):
        pass

    def begin(self, sequence, given, history, tokens):
        return None if "response_format" not in given else ("grammar", Made(begins=json.loads(given["reply_begins"])["from"]))

    def mask(self, rows, others):
        asked.append({sequence: tokens for sequence, _, _, tokens, _ in rows})
        return "bits", {sequence: at for at, (sequence, *_) in enumerate(rows)}, {sequence: late[sequence] for sequence, *_ in rows if sequence in late}


engine.put("schemas", MENU=MENU, UNUSABLE=object(), Schemas=Schemas)
choose = engine.Engine.choose
engine.Engine.choose = lambda self, bits, firsts: (chosen.append(firsts), choose(self, bits, firsts))
forward = engine.open({"file": f"{here}/../vllm/model.py", "blocks": 200, "schemas": True}, [4, 64, 1000], 64)[0]
words, prompt = [5, 2, *b"{}", 6, 11, *b'{"from": 3}'], [1, 2, 3]


def settled(call):
    while (answers := call()) is None:
        pass
    return answers


def first():
    return forward(0, [], [(0, [], prompt, 1, words), (1, [], prompt, 1, [])])


def ahead():
    return forward(0, [], [(0, prompt, [-1], 1, words), (1, prompt, [-1], 1, [])])


usual = [settled(call) for call in (first(), ahead())]
assert all(None not in answers and False not in answers for answers in usual), usual
for verdict in (False, None):
    for number in (0, 1):
        calls, asked[:], chosen[:] = [], [], []
        late.clear()
        for at, launch in enumerate((first, ahead)):
            if at == number == 0:
                late[0] = verdict
            calls.append(launch())
            late.clear()
        answers = [settled(calls[0])]
        if number:
            late[0] = verdict
        answers.append(settled(calls[1]))
        late.clear()
        assert [row[1] for row in answers] == [row[1] for row in usual], "a reply without a schema changes when another has no mask"
        assert answers[number][0] is verdict, f"call {number} has no mask in time and answers {answers[number][0]}"
        if number == 0:
            assert answers[1][0] is False and len(asked) == 1, f"what rests on a choice without a mask answers {answers[1][0]}, and a mask is made for it"
        else:
            assert answers[0] == usual[0]
        assert len(chosen) == 1, "the choice that was put off is not made"
        assert [settled(call) for call in (first(), ahead())] == usual, "a reply is another one after a mask that took long"
class Verdict:
    def __init__(self, guesses):
        self.guesses = guesses

    def judge(self, answer):
        return None if answer[: len(self.guesses)] == self.guesses else answer


right = usual[0][0]
for guesses, wanted in ((right, None), ([right[0] + 1], "kept"), ([], None)):
    tokens = [*prompt, *(guesses or [5])]
    plain = settled(forward(0, [], [(0, [], tokens, 2, words)]))
    late[0] = Verdict(guesses)
    answers = settled(forward(0, [], [(0, [], tokens, 2, words)]))
    late.clear()
    assert plain[0][:1] == right and answers == ([None] if wanted is None else plain), f"after the guesses {guesses} an entry answers {answers}"
print("ok   an entry whose mask takes long is not ready, nor is what rests on it, and all others go on")
