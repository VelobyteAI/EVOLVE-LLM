from witness import FAILED, LATER, Witness, guessed


def entry(sequence, keep, tokens, want=1, draw=0, source=None):
    return [sequence, sequence if source is None else source, keep, len(tokens), draw, want, *tokens]


def said(*events, prompts=([7, 8, 9],)):
    witness = Witness()
    for kind, words in events:
        witness.came(words) if kind == "in" else witness.told(words)
    return guessed(witness.count(), prompts)["guessed"]


PROMPT = entry(0, 0, [7, 8, 9])
assert said(("in", PROMPT), ("out", [5]), ("in", entry(0, 3, [5])), ("out", [6])) == 0, "a token that was told"
assert said(("in", entry(0, 0, [7, 8], want=0)), ("out", []), ("in", entry(0, 2, [9])), ("out", [5])) == 0, "a prompt in pieces"
assert said(("in", PROMPT), ("in", entry(0, 3, [LATER + 3])), ("out", [5]), ("out", [6]), ("in", entry(0, 4, [6])), ("out", [1])) == 0, "ahead by name"
assert said(("in", PROMPT), ("in", entry(0, 3, [5])), ("out", [5]), ("out", [6])) == 1, "right, but before it was told"
assert said(("in", PROMPT), ("out", [5]), ("in", entry(0, 3, [5, 6, 7], want=3)), ("out", [6, 7, 8])) == 2, "two guesses that were right"
assert said(("in", PROMPT), ("out", [5]), ("in", entry(0, 3, [5, 6], want=2)), ("out", [2, 1]), ("in", entry(0, 4, [2])), ("out", [3])) == 1, "a wrong guess"
assert said(("in", entry(0, 0, [7, 8, 9, 5], want=2)), ("out", [5, 6])) == 1, "a guess behind a prompt"
assert said(("in", PROMPT), ("out", [5]), ("in", entry(1, 3, [4], source=0)), ("out", [6])) == 1, "a guess in a sequence of its own"
assert said(("in", PROMPT), ("out", [5]), ("in", entry(1, 0, [7, 8, 9, 5])), ("out", [6])) == 0, "its own text read again"
assert said(("in", PROMPT), ("out", [5]), ("in", entry(1, 0, [7, 8, 1, 2])), ("out", [6])) == 0, "another prompt with the same beginning"
assert said(("in", entry(0, 0, [7, 8, 9], want=3, draw=2)), ("out", [5, 6, 4]), ("in", entry(0, 5, [4])), ("out", [3])) == 0, "tokens the callable drew itself"
assert said(("in", PROMPT), ("out", [FAILED]), ("in", PROMPT), ("out", [5]), ("in", entry(0, 3, [5])), ("out", [6])) == 0, "asked again after a failure"
assert said(("in", PROMPT + entry(1, 0, [7, 8, 9])), ("out", [5, 4]), ("in", entry(0, 3, [5]) + entry(1, 3, [4])), ("out", [6, 6])) == 0, "one prompt, two different choices"
cut = (("in", entry(0, 0, [7, 8])), ("out", [5]), ("in", entry(0, 2, [9])), ("out", [4]))
assert said(*cut) == 0, "a prompt cut where a choice was told"
assert said(*cut, prompts=([7, 8],)) == 1, "the same token where the prompt was over"
copies = (("in", PROMPT), ("out", [7]), ("in", entry(0, 3, [7, 8, 9], want=3)), ("out", [8, 9, 7]))
assert said(*copies) == 2, "guesses copied from the prompt, and right"
assert said(("in", PROMPT), ("out", [5]), ("in", entry(0, 3, [5, 9], want=2)), ("out", [1, 2])) == 1, "a token of the prompt at another place"
print("ok")
