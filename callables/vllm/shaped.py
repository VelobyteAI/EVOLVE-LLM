import json
import random
import sys
from array import array
from os.path import abspath, dirname

sys.path[:0] = [dirname(abspath(__file__)), f"{dirname(abspath(__file__))}/../process"]
import serve
from transformers import AutoTokenizer

SEQUENCES, LENGTH, VOCABULARY = 8, 256, 151936
FORM = {"type": "object", "properties": {"name": {"type": "string", "maxLength": 20}, "age": {"type": "integer", "minimum": 0, "maximum": 99}, "city": {"enum": ["Rome", "Oslo", "Lima"]}},
        "required": ["name", "age", "city"], "additionalProperties": False}
VALUE = json.dumps({"type": "json_schema", "json_schema": {"name": "person", "strict": True, "schema": FORM}}).encode()
config = json.load(open(sys.argv[1]))
tokenizer = AutoTokenizer.from_pretrained(config["model"], revision=config.get("engine", {}).get("revision"))
model = serve.Model(f"{dirname(abspath(__file__))}/model.py", 1)
model.open([SEQUENCES, LENGTH, VOCABULARY], 2048, {**config, "schemas": True})
from filling import LATE, Fillings

end, menu = tokenizer.convert_tokens_to_ids("<|im_end|>"), list(model.module.MENU)


WARM = {False: (), True: (("temperature", b"1"), ("seed", b"7")), "model": (("seed", b"7"),), "other": (("seed", b"8"),), "zero": (("temperature", b"0"), ("seed", b"7")), "null": (("temperature", b"0"), ("seed", b"8"))}


def words(prompt, warm):
    begins, out = json.dumps({"from": len(prompt)}).encode(), []
    for name, value in (("response_format", VALUE), ("reply_begins", begins), *WARM[warm]):
        out += [menu.index(name), len(value), *value]
    return out


def play(ahead, warm, guesses=0):
    told, waits, asked = [], 0, 0
    lines = serve.Sequences(model.forward, (SEQUENCES, LENGTH, VOCABULARY), 2048, lambda raised, answers: told.append((raised, list(answers))), *model.stores)
    prompts = [tokenizer.apply_chat_template([{"role": "user", "content": f"Invent person number {n}. Say who it is."}], add_generation_prompt=True, enable_thinking=False, tokenize=True, return_dict=False) for n in range(SEQUENCES)]
    settings = [words(prompt, warm) if n % 2 else [] for n, prompt in enumerate(prompts)]
    texts, done = [list(prompt) for prompt in prompts], [False] * SEQUENCES
    keeps, heard, right = [0] * SEQUENCES, {}, 0

    def send(rows):
        batch = [word for n, keep, tokens, want in rows for word in (n, n, keep, len(tokens), 0, want, *tokens)]
        lines.step(0, array("I", batch + [serve.FAILED] + [word for n, *_ in rows for word in (len(settings[n]), *settings[n])]))

    def read(rows):
        while rows and not told:
            lines.look()
        raised, answers = told.pop(0) if rows else (False, [])
        assert not raised
        for n, _, _, want in rows:
            yield n, answers[:want]
            answers = answers[want:]
        while answers:
            kind, query, start, count, *answers = answers
            assert kind == 5 and rows[query][3], "a report that nobody can read"
            heard[rows[query][0]], answers = (start, answers[:count]), answers[count:]

    while not all(done):
        own = {n: tokens if start == len(texts[n]) else [] for n, (start, tokens) in heard.items()} if guesses == "the drafter's" else dict.fromkeys(range(SEQUENCES), [end] * (guesses or 0))
        heard.clear()
        rows = [(n, keeps[n], texts[n][keeps[n] :] + own.get(n, []), 1 + len(own.get(n, []))) for n in range(SEQUENCES) if not done[n]]
        send(rows)
        calls = [[(n, len(texts[n]) + step, [serve.LATER + len(texts[n]) + step], 1) for n, *_ in rows] for step in range(ahead)]
        for later in calls:
            send(later)
        first, *others = [dict(read(entries)) for entries in (rows, *calls)]
        for n, *_ in rows:
            asked += 1
            assert serve.FAILED not in first[n], "an entry fails"
            if first[n][0] == serve.AGAIN:
                assert settings[n], "an entry without a schema has to wait"
                assert n not in heard, "an entry that waits has guesses"
                waits, keeps[n] = waits + 1, 0
                continue
            keeps[n] = len(texts[n])
            kept = own.get(n, []) if guesses == "the drafter's" else []
            count = next((at for at, guess in enumerate(kept) if first[n][at] != guess), len(kept))
            right += count
            for answer in [*first[n][: count + 1], *(answers[n][0] for answers in others)]:
                if answer == serve.AGAIN:
                    waits += 1
                    break
                if not done[n]:
                    texts[n].append(answer)
                    done[n] = answer == end or len(texts[n]) - len(prompts[n]) >= 90
            if ahead and not done[n]:
                keeps[n] = len(texts[n]) - 1
    lines.leave()
    replies = [text[len(prompt) :] for text, prompt in zip(texts, prompts)]
    for n in range(1, SEQUENCES, 2):
        person = json.loads(tokenizer.decode(replies[n][:-1]))
        assert set(person) == {"name", "age", "city"} and 0 <= person["age"] <= 99 and person["city"] in ("Rome", "Oslo", "Lima"), person
    print(f"ok   {f'{ahead} ahead' if ahead else 'one at a time'}, {'cold' if not warm else 'warm' if warm is True else warm}, {guesses} guesses: {waits} of {asked} entries had to wait, {right} guesses were right, one reply: {tokenizer.decode(replies[1][:-1])!r}", flush=True)
    return replies


def patient():
    masks = Fillings.masks

    def wait(self, *asked):
        made = masks(self, *asked)
        while any(got is LATE for got in made):
            made = masks(self, *asked)
        return made

    Fillings.masks = wait


def late(warm, usual):
    told, dice, planted = Fillings.told, random.Random(4), []

    def now_and_then(self, sequence, job):
        got = told(self, sequence, job)
        planted.append(got is LATE or dice.random() < 0.2)
        return LATE if planted[-1] else got

    Fillings.told = now_and_then
    for ahead, guesses in ((0, 0), (0, 3), (1, 0), (4, 0)):
        assert play(ahead, warm, guesses) == usual, "a filling that takes long changes a reply"
    Fillings.told = told
    assert sum(planted) > 20, "no filling took long"


def trouble(reply, broken):
    told, real, choices = [], model.module.choose, []

    def choose(*args):
        choices.append(args)
        if len(choices) == broken:
            raise MemoryError("planted: a choice that was put off fails")
        return real(*args)

    lines = serve.Sequences(model.forward, (SEQUENCES, LENGTH, VOCABULARY), 2048, lambda raised, answers: told.append((raised, list(answers))), *model.stores)
    prompt = tokenizer.apply_chat_template([{"role": "user", "content": "Invent person number 1. Say who it is."}], add_generation_prompt=True, enable_thinking=False, tokenize=True, return_dict=False)
    settings = words(prompt, False)

    def send(keep, tokens):
        lines.step(0, array("I", [1, 1, keep, len(tokens), 0, 1, *tokens, serve.FAILED, len(settings), *settings]))

    send(0, prompt)
    send(len(prompt), reply[:1])
    lines.finish()
    model.module.choose = choose
    for step in range(1, 8):
        send(len(prompt) + step, [serve.LATER + len(prompt) + step])
    lines.finish()
    model.module.choose = real
    lines.leave()
    answers = [(raised, *got[:1]) for raised, got in told[2:]]
    assert any(raised for raised, *_ in answers), "the planted fault did not happen"
    for step, (raised, *got) in enumerate(answers, 2):
        assert raised or got in ([reply[step]], [serve.FAILED]), f"after a failed choice, call {step} answers {got} and not {reply[step]}, without an error"


def leftover():
    module, hold = model.module, model.stores[2][-1]
    choose, launch, copies = module.choose, module.launch, []

    def fails(*_):
        raise MemoryError("planted: a choice that was put off fails")

    def watch(worker, output, *rest):
        copies.append([(copy.src_block_id, copy.dst_block_id) for copy in output.kv_cache_block_copies])
        return launch(worker, output, *rest)

    prompt = (tokenizer.encode("Invent a person. Say who it is.") * 9)[:40]
    settings, module.launch = words(prompt, False), watch
    hold([(0, 0, 0, len(prompt))])
    while serve.settled(model.forward(0, [], [(0, [], prompt, 1, settings)])) == [False]:
        pass
    for planted in (False, True):
        hold([(0, 0, len(prompt), len(prompt) + 1)])
        model.forward(0, [], [(0, prompt, [-1], 1, settings)])
        hold([(1, 0, 24, 40)])
        module.choose = fails if planted else choose
        try:
            serve.settled(model.forward(0, [], [(1, prompt[:24], prompt[24:], 1, [])]))
            assert not planted, "the planted fault did not happen"
        except MemoryError:
            assert planted
        module.choose = choose
        if not planted:
            assert copies[-1], "the texts share no block that has to be copied"
        hold([(1, 1, 0, 40)])
        serve.settled(model.forward(0, [], [(1, [], prompt, 1, [])]))
        assert not copies[-1], f"a failed call leaves its copies {copies[-1]} to the next one"
    module.launch = launch
    hold([(n, n, 0, 0) for n in range(2)])


for warm in (False, True, *["model"] * bool(config.get("defaults"))):
    usual = play(0, warm)
    cold = cold if warm else usual
    for ahead in (1, 2, 5):
        assert play(ahead, warm) == usual, "going ahead changes a reply"
    assert play(0, warm, 3) == usual, "guesses change a reply"
    if (config.get("engine", {}).get("speculative_config") or {}).get("model"):
        assert play(0, warm, "the drafter's") == usual, "the drafter's guesses change a reply"
    late(warm, usual)
if config.get("defaults"):
    drawn, other, zero, null = (play(0, warm) for warm in ("model", "other", "zero", "null"))
    assert zero[1::2] == null[1::2] != drawn[1::2] != other[1::2] and zero[1::2] != other[1::2], "a temperature of 0 is drawn, or nothing sent is not"
    print("ok   the model's own temperature counts where none is sent, and 0 gives the most likely token")
patient()
for broken in range(2, 7):
    trouble(cold[1], broken)
print("ok   a choice that was put off and fails gives an error and no old answer")
if config.get("share"):
    leftover()
    print("ok   a failed call leaves no copies to the next one")
print("ok   replies under a schema are the same one at a time, ahead and with guesses")
