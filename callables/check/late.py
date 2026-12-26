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
usual, copies = engine.Engine.choose, []
launch = engine.Engine.launch
engine.Engine.launch = lambda self, output, *rest: (copies.append(list(output.kv_cache_block_copies)), launch(self, output, *rest))[1]
forward, _, *stores = engine.open({"file": f"{here}/../vllm/model.py", "blocks": 200, "schemas": True, "share": True}, [4, 64, 1000], 64)
hold, text = stores[2][-1], [1, 2, 3, 4, 5, 6]


def fails(self, *_):
    self.open = None
    raise MemoryError("planted")


for planted in (False, True):
    hold([(0, 0, 0, 6)])
    settled(forward(0, [], [(0, [], text, 1, words)]))
    hold([(0, 0, 6, 7)])
    forward(0, [], [(0, text, [-1], 1, words)])
    engine.Engine.choose = fails if planted else usual
    hold([(1, 0, 5, 6)])
    try:
        settled(forward(0, [], [(1, text[:5], [9], 1, [])]))
        assert not planted and copies[-1], "the texts share no block that has to be copied, or the planted fault did not happen"
    except MemoryError:
        assert planted
    engine.Engine.choose = usual
    hold([(1, 1, 0, 6)])
    settled(forward(0, [], [(1, [], text, 1, [])]))
    assert not copies[-1], f"a call whose choice fails leaves its copies {copies[-1]} to the next one"
print("ok   an entry whose mask takes long is not ready, nor is what rests on it, and all others go on")
