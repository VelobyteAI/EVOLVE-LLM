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
config = {"places": 1, "store_bytes": 200_000_000, **json.load(open(sys.argv[1])), "store": 1}
use = int(sys.argv[2]) if sys.argv[2:] else config["engine"]["speculative_config"].get("num_speculative_tokens", 3)
tokenizer = AutoTokenizer.from_pretrained(config["model"])
model = serve.Model(f"{here}/model.py", 1)
model.open([ROWS, LENGTH, VOCABULARY], 8192, config)
engine = next(cell.cell_contents for cell in model.forward.__closure__ if hasattr(cell.cell_contents, "model_executor"))
forward, dice, end = model.forward, random.Random(4), tokenizer.convert_tokens_to_ids("<|im_end|>")
DID = "painted sold visited forgot measured described".split()
WHO, WHAT = "baker sailor teacher painter farmer pilot".split(), "bridge garden library harbour clock forest".split()


def ask(rows, moves=()):
    call = forward(0, list(moves), rows)
    answers = serve.settled(call)
    return answers, {rows[row][0]: guess for row, guess in getattr(call, "guesses", {}).items()}


def blind(worker):
    runner = worker.model_runner
    heads = {runner.kv_caches_by_layer[name].data_ptr() for name in runner.speculator.draft_attn_layer_names}
    whole, runner.kv_caches = runner.kv_caches, [cache for cache in runner.kv_caches if cache.data_ptr() not in heads]
    worker.whole = whole
    return len(whole) - len(runner.kv_caches)


def seeing(worker):
    worker.model_runner.kv_caches = worker.whole


def moved():
    carry = model.stores[1]
    ways = {"a copy": 0, "the store": 0, "a copy without the drafter's layer": 0}
    for salt in range(12):
        text = tokenizer.encode(" ".join(f"The {dice.choice(WHO)} {dice.choice(DID)} the {dice.choice(WHAT)} near the {dice.choice(WHAT)}, and" for _ in range(12)))
        for other in (1, 2, 3):
            ask([(other, [], [dice.randrange(1000, 90000) for _ in text], 1, [])])
        ask([(0, [], text, 1, [])])
        last = (text[:-1], text[-1:], 1, [])
        _, usual = ask([(0, *last)])
        _, copied = ask([(1, *last)], [(0, 1, len(text) - 1)])
        ways["a copy"] += copied[1] == usual[0]
        carry((0, 0), (1, 0), len(text) - 1)
        carry((1, 0), (0, 2), len(text) - 1)
        _, stored = ask([(2, *last)])
        ways["the store"] += stored[2] == usual[0]
        assert engine.model_executor.collective_rpc(blind) == [1]
        _, bare = ask([(3, *last)], [(0, 3, len(text) - 1)])
        engine.model_executor.collective_rpc(seeing)
        ways["a copy without the drafter's layer"] += bare[3] == usual[0]
    print(f"the same guesses in 12 texts after {ways}", flush=True)
    assert ways["a copy"] == ways["the store"] == 12 > ways["a copy without the drafter's layer"], "copies lose what the drafter knows"


def failing():
    real, texts = model.module.draft, [tokenizer.encode(f"The {who} number {n} said") for n, who in enumerate(WHO[:3])]
    usual, _ = ask([(n, [], text, 1, []) for n, text in enumerate(texts)])
    model.module.draft = lambda *_: 1 / 0
    broken, none = ask([(n, [], text, 1, []) for n, text in enumerate(texts)])
    model.module.draft = real
    _, still = ask([(n, text, answer, 1, []) for n, (text, answer) in enumerate(zip(texts, usual))])
    _, anew = ask([(n, [], text, 1, []) for n, text in enumerate(texts)])
    assert broken == usual and none == still == {} and len(anew) == 3, (broken, usual, none, still, anew)
    print("ok   a drafter that fails costs guesses and no answer", flush=True)


def play(guess):
    prompts = [tokenizer.apply_chat_template([{"role": "user", "content": f"Write a long story about a {dice.choice(WHO)} number {n} and a {dice.choice(WHAT)}."}], add_generation_prompt=True, enable_thinking=False,
                                             tokenize=True, return_dict=False) for n in range(ROWS)]
    texts, guesses = [], {}
    for n, prompt in enumerate(prompts):
        ((chosen,),), guess_of = ask([(n, [], prompt, 1, [])])
        texts.append([*prompt, chosen])
        guesses.update(guess_of)
    told, steps, right, begun = 0, 0, [0] * (use + 1), time.perf_counter()
    while rows := [n for n, text in enumerate(texts) if end not in text[len(prompts[n]) :] and len(text) - len(prompts[n]) < WORDS]:
        batch = []
        for n in rows:
            start, tokens = guesses.get(n, (0, []))
            assert not guess or start == len(texts[n]), f"the guesses are for place {start} and the text has {len(texts[n])}"
            batch.append((n, texts[n][:-1], [texts[n][-1], *(tokens[:use] if guess else [])], 1 + (use if guess else 0), []))
        replies, guesses = ask(batch)
        for (n, _, tokens, *_), answers in zip(batch, replies):
            count = 0
            while count < len(tokens) - 1 and answers[count] == tokens[count + 1]:
                count += 1
            right[count] += 1
            texts[n] += answers[: count + 1]
            told, steps = told + count + 1, steps + 1
    took, calls = time.perf_counter() - begun, max(1, steps / ROWS)
    print(f"{'with' if guess else 'without'} guesses: {told / steps:.2f} tokens a step and row, {told / took:.0f} tokens a second, about {1000 * took / calls:.1f} ms a call; right guesses {right}", flush=True)
    return [text[len(prompt) :][:WORDS] for text, prompt in zip(texts, prompts)]


def forgetful(worker):
    speculator = worker.model_runner.speculator
    worker.propose, real = speculator.propose, speculator.propose
    speculator.propose = lambda *args, **rest: real(*args[:6], args[6] * 0, *args[7:], **rest)


def mindful(worker):
    worker.model_runner.speculator.propose = worker.propose


def wide(planted=False):
    same, tried, more = 0, 0, use + 1
    planted and engine.model_executor.collective_rpc(forgetful)
    for salt in range(8):
        text = tokenizer.encode(f"Story {salt}. The {dice.choice(WHO)} went to the {dice.choice(WHAT)}. ")
        reply = list(text)
        for _ in range(more + 1):
            (answer,), _ = ask([(0, reply[:-1] if len(reply) > len(text) else [], reply[-1:] if len(reply) > len(text) else text, 1, [])])
            reply += answer
        for right in range(more + 1):
            guesses = reply[len(text) + 1 : len(text) + 1 + right] + [11] * (more - right)
            ask([(1, [], text, 1, [])])
            (answers,), told = ask([(1, text, [reply[len(text)], *guesses], 1 + more, [])])
            assert answers[: right + 1] == reply[len(text) + 1 : len(text) + 2 + right], "more guesses than the drafter gives change an answer"
            count = next((n for n in range(more) if answers[n] != guesses[n]), more)
            whole = [*text, reply[len(text)], *answers[: count + 1]]
            assert told[1][0] == len(whole)
            _, after = ask([(1, whole[:-1], whole[-1:], 1, [])])
            ask([(2, [], whole[:-1], 1, [])])
            _, usual = ask([(2, whole[:-1], whole[-1:], 1, [])])
            tried, same = tried + 1, same + (after[1] == usual[2])
    planted and engine.model_executor.collective_rpc(mindful)
    print(f"{'planted: ' if planted else ''}after {more} guesses the drafter goes on as usual in {same} of {tried} cases", flush=True)
    assert (same < tried) if planted else (same == tried)


failing()
moved()
wide()
wide(planted=True)
for turn in range(3):
    state = dice.getstate()
    plain = play(False)
    dice.setstate(state)
    other = play(True)
    print(f"  {sum(a == b[: len(a)] or b == a[: len(b)] for a, b in zip(plain, other))} of {ROWS} replies are the same")
