"""Which control characters the callable's masks let into a text of a JSON reply."""
import json, sys, time
from types import SimpleNamespace as Made
from transformers import AutoTokenizer

sys.path.insert(0, "callables/vllm")
import schemas

words = AutoTokenizer.from_pretrained(sys.argv[1])
schemas.cached_tokenizer_from_config = lambda model: words
model = Made(try_get_generation_config=lambda: {"eos_token_id": [151645, 151643]}, hf_config=Made(model_type="qwen3"))
made = schemas.Schemas(Made(model_config=model, structured_outputs_config=Made(disable_any_whitespace=False), speculative_config=None), 151936, {})
single = {n: words.decode([n]) for n in range(151643)}
control = {n: t for n, t in single.items() if any(ord(c) < 32 for c in t)}
for turn, (name, text) in enumerate({"any text": {"type": "string"}, "maxLength": {"type": "string", "maxLength": 12}, "minLength": {"type": "string", "minLength": 1}, "minLength and maxLength": {"type": "string", "minLength": 1, "maxLength": 12}, "pattern .*": {"type": "string", "pattern": "^.*$"}, "json_object": None}.items()):
    value = {"type": "json_object"} if text is None else {"type": "json_schema", "json_schema": {"name": "it", "schema": {"type": "object", "properties": {"a": text}, "required": ["a"], "additionalProperties": False}}}
    given = {"response_format": json.dumps(value).encode(), "reply_begins": b'{"from": 4}'}
    while (begun := made.begin(given)) is False:
        time.sleep(0.01)
    tokens = words('{"a": "x', add_special_tokens=False)["input_ids"]
    bits, firsts = made.mask([(turn, begun, 0, [1, 2, 3, 4] + tokens, 1)])
    row = bits[firsts[turn]].numpy().astype("uint32")
    free = [t for n, t in control.items() if row[n >> 5] >> (n & 31) & 1]
    print(f"{name}: {len(free)} of {len(control)} tokens with a control character may come, with", sorted({ord(c) for t in free for c in t if ord(c) < 32}))
