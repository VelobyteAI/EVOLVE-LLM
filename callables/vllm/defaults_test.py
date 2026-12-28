import contextlib
import io
import itertools
import json
import os
import sys
import tempfile
from os.path import abspath, dirname

sys.path[:0] = [dirname(abspath(__file__)), f"{dirname(abspath(__file__))}/../process"]
import model
import serve
from vllm.config import ModelConfig
from vllm.entrypoints.openai.chat_completion.protocol import ChatCompletionRequest
from vllm.entrypoints.openai.completion.protocol import CompletionRequest

NEEDS, SECONDS = ("vllm", "model"), 120
VOCABULARY, NAMES = 151936, ("temperature", "top_p", "top_k", "min_p")
FILES = [
    {"do_sample": True, "temperature": 0.6, "top_k": 20, "top_p": 0.95}, {}, {"do_sample": False}, {"do_sample": False, "temperature": 0.7}, {"top_p": 0.8}, {"temperature": 0.0, "top_k": 5}, {"temperature": 1.0, "top_k": 50, "top_p": 1.0},
    {"temperature": 0.7, "top_k": 20, "top_p": 0.8, "min_p": 0.05, "repetition_penalty": 1.05, "max_new_tokens": 2048}, {"repetition_penalty": 1.0, "temperature": 0.3}, {"temperature": 0.001, "top_k": 7},
]
VALUES = {"temperature": (None, 0, 0.0, 0.005, 1.3), "top_p": (None, 1, 0.5), "top_k": (None, 0, -1, 7), "min_p": (None, 0, 0.2)}


def words(sent):
    out = []
    for place, name in enumerate(model.MENU):
        if sent.get(name) is not None:
            value = json.dumps(sent[name]).encode()
            out += [place, len(value), *value]
    return out


def told(params):
    return {name: max(0, getattr(params, name)) for name in NAMES}


before, seen = dict(model.USUAL), 0
assert told(model.sampling([], VOCABULARY)) == {"temperature": 0, "top_p": 1, "top_k": 0, "min_p": 0}, "without defaults a client that sends nothing gets another token than the most likely"
with tempfile.TemporaryDirectory() as work:
    for name in os.listdir(sys.argv[1]):
        name == "generation_config.json" or os.symlink(os.path.realpath(f"{sys.argv[1]}/{name}"), f"{work}/{name}")
    for file in FILES:
        with open(f"{work}/generation_config.json", "w") as out:
            json.dump(file, out)
        settings = ModelConfig(model=work)
        asked = settings.get_diff_sampling_param()
        model.USUAL.clear()
        model.USUAL.update(before)
        with contextlib.redirect_stderr(io.StringIO()) as said:
            model.follow(settings, VOCABULARY)
        lines = [line for line in said.getvalue().splitlines() if line.startswith("the model also asks for ")]
        assert lines == ["the model also asks for repetition_penalty 1.05, max_tokens 2048, which this callable does not apply"] * ("max_new_tokens" in file), said.getvalue()
        used = model.sampling([], VOCABULARY)
        shown = f"where a client sends nothing, the model's own settings count: {', '.join(f'{name} {getattr(used, name)}' for name in NAMES)}"
        assert shown in said.getvalue().splitlines() and (file.get("temperature") != 0.001 or "temperature 0.01," in shown), said.getvalue()
        for values in itertools.product(*VALUES.values()):
            sent = dict(zip(VALUES, values))
            for given in (sent, {name: value for name, value in sent.items() if value is not None}):
                chat = ChatCompletionRequest(model="x", messages=[{"role": "user", "content": "x"}], **given).to_sampling_params(1, asked)
                plain = CompletionRequest(model="x", prompt="x", **given).to_sampling_params(1, asked)
                own = told(model.sampling(words(given), VOCABULARY))
                assert own == told(chat) == told(plain), f"{file} and {given}: {own}, and vLLM's server takes {told(chat)} and {told(plain)}"
                assert sent["temperature"] != 0 or own == {"temperature": 0, "top_p": 1, "top_k": 0, "min_p": 0}, f"a temperature of 0 does not give the most likely token: {own}"
                seen += 1
for config, reason in (({"defaults": "vllm"}, 'only be "model"'), ({"defaults": True}, 'only be "model"'), ({"defaults": "model", "menu": False}, '"menu" cannot be false')):
    try:
        serve.Model(model.__file__, 1).open((1, 1, 1), 1, config)
    except (serve.Broken, serve.Refused) as error:
        assert reason in str(error), error
    else:
        raise AssertionError(f"{config} opens")
print(f"ok   {seen} requests get the settings that vLLM's own server gives them, with {len(FILES)} files of a model")
