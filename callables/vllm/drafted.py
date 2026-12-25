import json
import random
import sys
import time
from os.path import abspath, dirname

here = dirname(abspath(__file__))
sys.path[:0] = [here, f"{here}/../process"]
import serve
from transformers import AutoTokenizer

ROWS, LENGTH, VOCABULARY, WORDS = 16, 1024, 151936, 300
config = {**json.load(open(sys.argv[1])), "store": 1}
use = int(sys.argv[2]) if sys.argv[2:] else config["engine"]["speculative_config"].get("num_speculative_tokens", 3)
tokenizer = AutoTokenizer.from_pretrained(config["model"])
model = serve.Model(f"{here}/model.py", 1)
model.open([ROWS, LENGTH, VOCABULARY], 8192, config)
forward, dice, end = model.forward, random.Random(4), tokenizer.convert_tokens_to_ids("<|im_end|>")
WHO, WHAT = "baker sailor teacher painter farmer pilot".split(), "bridge garden library harbour clock forest".split()


def ask(rows):
    return serve.settled(forward(0, [], rows))


def play(guess):
    prompts = [tokenizer.apply_chat_template([{"role": "user", "content": f"Write a long story about a {dice.choice(WHO)} number {n} and a {dice.choice(WHAT)}."}], add_generation_prompt=True, enable_thinking=False,
                                             tokenize=True, return_dict=False) for n in range(ROWS)]
    texts, guesses = [], {}
    for n, prompt in enumerate(prompts):
        (chosen,), = ask([(n, [], prompt, 1, [])])
        texts.append([*prompt, chosen])
        guesses.update(getattr(forward, "guesses", {}))
    told, steps, right, begun = 0, 0, [0] * (use + 1), time.perf_counter()
    while rows := [n for n, text in enumerate(texts) if end not in text[len(prompts[n]) :] and len(text) - len(prompts[n]) < WORDS]:
        batch = []
        for n in rows:
            start, tokens = guesses.get(n, (0, []))
            assert not guess or start == len(texts[n]), f"the guesses are for place {start} and the text has {len(texts[n])}"
            batch.append((n, texts[n][:-1], [texts[n][-1], *(tokens[:use] if guess else [])], 1 + (use if guess else 0), []))
        for (n, _, tokens, *_), answers in zip(batch, ask(batch)):
            count = 0
            while count < len(tokens) - 1 and answers[count] == tokens[count + 1]:
                count += 1
            right[count] += 1
            texts[n] += answers[: count + 1]
            told, steps = told + count + 1, steps + 1
        guesses = dict(getattr(forward, "guesses", {}))
    took, calls = time.perf_counter() - begun, max(1, steps / ROWS)
    print(f"{'with' if guess else 'without'} guesses: {told / steps:.2f} tokens a step and row, {told / took:.0f} tokens a second, about {1000 * took / calls:.1f} ms a call; right guesses {right}", flush=True)
    return [text[len(prompt) :][:WORDS] for text, prompt in zip(texts, prompts)]


for turn in range(3):
    state = dice.getstate()
    plain = play(False)
    dice.setstate(state)
    other = play(True)
    print(f"  {sum(a == b[: len(a)] or b == a[: len(b)] for a, b in zip(plain, other))} of {ROWS} replies are the same")
