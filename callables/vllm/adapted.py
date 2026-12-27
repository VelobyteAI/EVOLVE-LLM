import json
import os
import subprocess
import sys
import tempfile
from array import array
from os.path import abspath, dirname

SEQUENCES, LENGTH, VOCABULARY, REPLY, LIMIT = 24, 256, 151936, 48, 0.03
NAMES = ["base", "poet", "cook"]
config, here = json.load(open(sys.argv[1])), dirname(abspath(__file__))
config.pop("thinking_ends", None)
config["dtype"] = "bfloat16"


def make(folder, seed):
    import torch
    from safetensors.torch import save_file
    from transformers import AutoConfig

    own, dice, parts = AutoConfig.from_pretrained(config["model"]), torch.Generator().manual_seed(seed), {}
    inner, heads, few = own.hidden_size, own.num_attention_heads * own.head_dim, own.num_key_value_heads * own.head_dim
    sizes = {"self_attn.q_proj": (inner, heads), "self_attn.k_proj": (inner, few), "self_attn.v_proj": (inner, few), "self_attn.o_proj": (heads, inner), "mlp.gate_proj": (inner, own.intermediate_size), "mlp.down_proj": (own.intermediate_size, inner)}
    for layer in range(own.num_hidden_layers):
        for name, (width, height) in sizes.items():
            parts[f"base_model.model.model.layers.{layer}.{name}.lora_A.weight"] = torch.randn(8, width, generator=dice) * 0.03
            parts[f"base_model.model.model.layers.{layer}.{name}.lora_B.weight"] = torch.randn(height, 8, generator=dice) * 0.03
    os.makedirs(folder)
    save_file(parts, f"{folder}/adapter_model.safetensors")
    json.dump({"peft_type": "LORA", "r": 8, "lora_alpha": 8, "target_modules": sorted({name.split(".")[1] for name in sizes}), "bias": "none", "task_type": "CAUSAL_LM"}, open(f"{folder}/adapter_config.json", "w"))


def questions():
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(config["model"])
    begins = "You are a patient guide in a small museum by the sea. You know every picture, every boat and every map in it, and you answer in one or two short sentences. "
    return [tokenizer.encode(f"{begins}Question {n // len(NAMES)}: what hangs in room {n // len(NAMES) + 1}? Answer:") for n in range(SEQUENCES)]


def judge(folder, kind):
    from vllm import LLM, SamplingParams
    from vllm.lora.request import LoRARequest

    more = dict(enable_lora=True, max_loras=2, max_lora_rank=8) if kind == "adapters" else {}
    engine = LLM(model=config["model"], dtype=config["dtype"], max_model_len=LENGTH, max_num_seqs=SEQUENCES, enable_prefix_caching=False, **{**config["engine"], **more})
    asks = [LoRARequest(name, NAMES.index(name), f"{folder}/{name}") if name != "base" and more else None for name in (NAMES[n % len(NAMES)] for n in range(SEQUENCES))]
    replies = engine.generate([{"prompt_token_ids": prompt} for prompt in questions()], SamplingParams(temperature=0, max_tokens=REPLY, ignore_eos=True), lora_request=asks if more else None)
    json.dump([list(reply.outputs[0].token_ids) for reply in replies], open(f"{folder}/{kind}.json", "w"))


if len(sys.argv) > 2:
    judge(*sys.argv[2:])
    sys.exit()
sys.path[:0] = [here, f"{here}/../process"]
import serve

with tempfile.TemporaryDirectory() as folder:
    for seed, name in enumerate(NAMES[1:]):
        make(f"{folder}/{name}", seed)
    for kind in ("adapters", "plain"):
        subprocess.run([sys.executable, abspath(__file__), sys.argv[1], folder, kind], check=True)
    wanted, plain = (json.load(open(f"{folder}/{kind}.json")) for kind in ("adapters", "plain"))
    model = serve.Model(f"{here}/model.py", 1)
    model.open([SEQUENCES, LENGTH, VOCABULARY], 2048, {**config, "base": "base", "adapters": {name: f"{folder}/{name}" for name in NAMES[1:]}})
menu, prompts = list(model.module.MENU), questions()


def play(whole=False, ahead=0, guesses=0, stray=False, kinds=None):
    told, tally = [], [[0, 0] for _ in range(2)]
    texts, length = [prompt + reply for prompt, reply in zip(prompts, wanted)], max(map(len, prompts))
    lines = serve.Sequences(model.forward, (SEQUENCES, LENGTH, VOCABULARY), 2048, lambda raised, answers: told.append((raised, list(answers))), *model.stores, kinds=serve.compared(model.module.MENU) if kinds is None else kinds)

    def send(rows):
        settings = [json.dumps(NAMES[n % len(NAMES)]).encode() for n, *_ in rows]
        lines.step(0, array("I", [word for n, source, keep, tokens, want in rows for word in (n, source, keep, len(tokens), 0, want, *tokens)] + [serve.FAILED] + [word for own in settings for word in (2 + len(own), menu.index("model"), len(own), *own)]))

    def read(rows):
        raised, answers = told.pop(0)
        assert not raised
        for n, _, keep, tokens, want in rows:
            yield n, keep + len(tokens) - want + 1, answers[:want]
            answers = answers[want:]

    def count(rows, valid):
        chosen = {}
        for n, end, answers in read(rows):
            for place, answer in enumerate(answers, end):
                if n in valid and len(prompts[n]) <= place < len(texts[n]):
                    tally[bool(n % len(NAMES))][answer != texts[n][place]] += 1
            chosen[n] = valid.get(n, False) and end < len(texts[n]) and answers[0] == texts[n][end]
        return {n: True for n, right in chosen.items() if right}

    everybody = dict.fromkeys(range(SEQUENCES), True)
    if whole:
        rows = [(n, n, 0, texts[n][:-1], REPLY) for n in range(SEQUENCES)]
        send(rows)
        lines.finish()
        count(rows, everybody)
    keeps = [0] * SEQUENCES
    for step in range(0 if whole else REPLY - ahead - guesses):
        rows = []
        for n in range(SEQUENCES):
            source = (n + 1) % SEQUENCES if stray and step % 5 == 3 else n
            keep, end = 30 if source != n else keeps[n], len(prompts[n]) + step
            rows.append((n, source, keep, texts[n][keep : end + guesses], 1 + guesses))
            keeps[n] = end
        send(rows)
        calls = [[(n, n, len(prompts[n]) + step + more, [serve.LATER + len(prompts[n]) + step + more], 1) for n in range(SEQUENCES)] for more in range(ahead)]
        for later in calls:
            send(later)
        lines.finish()
        valid = everybody
        for entries in [rows, *calls]:
            valid = count(entries, valid)
    lines.leave()
    return tally


def share(right, wrong):
    return wrong / (right + wrong)


alike = sum(wanted[n] == plain[n] for n in range(0, SEQUENCES, len(NAMES)))
print(f"vLLM's own engine gives {alike} of {SEQUENCES // len(NAMES)} replies without an adapter the same in two runs, one of them with others that use one", flush=True)
assert all(wanted[n] != plain[n] for n in range(SEQUENCES) if n % len(NAMES)), "an adapter changes nothing, so this test would show nothing"
for name, how in (("in one piece", {"whole": True}), ("one at a time", {}), ("two ahead", {"ahead": 2}), ("with guesses", {"guesses": 2}), ("from another adapter's text", {"stray": True})):
    base, own = play(**how)
    print(f"{name}: {base[1]} of {sum(base)} tokens without an adapter differ from vLLM's own engine, and {own[1]} of {sum(own)} with one", flush=True)
    assert sum(own) > SEQUENCES * REPLY / 3 and max(share(*base), share(*own)) < LIMIT, "too many differ"
_, mixed = play(stray=True, kinds={})
assert share(*mixed) > LIMIT, f"texts that go on under another adapter are not noticed: {mixed}"
print(f"ok   the next token is that of vLLM's own engine, and without the comparison {mixed[1]} of {sum(mixed)} are not")
