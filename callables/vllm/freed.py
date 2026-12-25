import json
import sys
from array import array
from os.path import abspath, dirname

here = dirname(abspath(__file__))
sys.path[:0] = [here, f"{here}/../process"]
import serve

ROWS, LENGTH, VOCABULARY, MORE = 4, 512, 151936, 6
model = serve.Model(sys.argv[2] if sys.argv[2:] else f"{here}/model.py", 1)
model.open([ROWS, LENGTH, VOCABULARY], 2048, {**json.load(open(sys.argv[1])), "share": True})
BLOCK, told = model.stores[2][1], []
assert BLOCK * 3 + MORE < LENGTH, f"a block has {BLOCK} tokens, too many for this test"
lines = serve.Sequences(model.forward, (ROWS, LENGTH, VOCABULARY), 2048, lambda raised, answers: told.append((raised, list(answers))), *model.stores)


def send(sequence, keep, tokens, want=1):
    lines.step(0, array("I", [sequence, sequence, keep, len(tokens), 0, want, *tokens]))


def ask(*entry):
    send(*entry)
    lines.finish()
    raised, answers = told.pop()
    assert not raised and serve.FAILED not in answers, "a call fails"
    return answers


wrong = failed = 0
for salt in range(12):
    prompt = [(n * 7919 + salt * 104729) % 90000 + 100 for n in range(BLOCK * (1 + salt % 3) - 2)]
    whole = [*prompt, *ask(1, 0, prompt)]
    for _ in range(MORE):
        whole += ask(1, len(whole) - 1, whole[-1:])
    end = len(prompt)
    ask(0, 0, prompt)
    assert ask(0, end, [whole[end], *((token + 1) % 90000 for token in whole[end + 1 : end + 5])], 5)[0] == whole[end + 1]
    send(0, end + 1, [whole[end + 1]])
    for step in range(3):
        send(0, end + 2 + step, [serve.LATER + end + 2 + step])
    lines.finish()
    got, told[:] = [words[0] if words else serve.FAILED for _, words in told], []
    failed += serve.FAILED in got
    wrong += any(token not in (serve.FAILED, right) for token, right in zip(got, whole[end + 2 :]))
if wrong or failed:
    sys.exit(f"FAIL of 12 texts that gave a block back and went ahead, {wrong} got a wrong token and {failed} a failed call")
print(f"ok   a text that gives a block of {BLOCK} tokens back goes ahead rightly")
