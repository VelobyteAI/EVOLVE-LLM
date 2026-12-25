import json, sys, time
from types import SimpleNamespace as Made
from transformers import AutoTokenizer

sys.path.insert(0, "callables/vllm")
import schemas
from rule import A, B, MAY, MUST, call, rule

words = AutoTokenizer.from_pretrained(sys.argv[1])
VOCABULARY = 151936
schemas.cached_tokenizer_from_config = lambda model: words
model = Made(try_get_generation_config=lambda: {"eos_token_id": [151645, 151643]}, hf_config=Made(model_type="qwen3"))
settings = Made(model_config=model, structured_outputs_config=Made(disable_any_whitespace=False), speculative_config=None)
made = schemas.Schemas(settings, VOCABULARY, {})
PROMPT = list(range(1000, 1020))
MARKERS = [t["id"] for t in json.load(open(sys.argv[1] + "/tokenizer.json"))["added_tokens"] if t["id"] not in made.ends]
turn = 0


def allowed(text, reply):
    """Which tokens may come after this much of a reply, by the callable's own mask."""
    global turn
    turn += 1
    given = {"response_format": text.encode(), "reply_begins": json.dumps({"from": len(PROMPT)}).encode()}
    while (begun := made.begin(given)) is False:
        time.sleep(0.01)
    assert begun is not schemas.UNUSABLE, "the callable can't use the rule"
    bits, firsts = made.mask([(turn, begun, 0, PROMPT + reply, 1)])
    row = bits[firsts[turn]].numpy().astype("uint32")
    return lambda n: bool(row[n >> 5] >> (n & 31) & 1)


def ids(text):
    return words(text, add_special_tokens=False)["input_ids"]


bad = 0
def tell(name, ok, *more):
    global bad
    bad += not ok
    print("ok  " if ok else "BAD ", name, *([] if ok else more))


must, one, named, may = rule(MUST, False, ["get_time", "f"]), rule(MUST, True, ["get_time", "f"]), rule(MUST, True, ["f"]), rule(MAY, True, ["get_time", "f"])
for name, text, reply in (("required", must, A + "\n" + B), ("required, one at most", one, A), ("a named function", named, B), ("one at most", may, "I'll look.\n" + A)):
    whole = ids(reply)
    ends, passes, marked = [], [], set()
    for n in range(len(whole) + 1):
        may_come = allowed(text, whole[:n])
        ends.append(any(may_come(e) for e in made.ends))
        if n < len(whole): passes.append(may_come(whole[n]))
        marked |= {m for m in MARKERS if may_come(m) and not (n < len(whole) and whole[n] == m)}
    opens = [n for n, t in enumerate(whole) if t == 151657]
    closes = [n for n, t in enumerate(whole) if t == 151658]
    within = [n for a, b in zip(opens, closes) for n in range(a + 1, b + 1)]
    tell(f"{name}: every token of the reply may come", all(passes), passes)
    tell(f"{name}: an end token before the first call is " + ("allowed, since text may stand alone" if text is may else "barred"), all(ends[: opens[0] + 1]) if text is may else not any(ends[: opens[0] + 1]), ends)
    tell(f"{name}: an end token at any of {len(within)} places inside a call is barred", bool(within) and not any(ends[n] for n in within), ends)
    tell(f"{name}: after the last call it may end", ends[-1], ends)
    print("     other markers that may come somewhere:", sorted(words.decode([m]) for m in marked))
for name, text in (("required, one at most", one), ("a named function", named), ("one at most", may)):
    may_come = allowed(text, ids(B if text is named else A))
    others = [n for n in range(VOCABULARY) if may_come(n) and n not in made.ends]
    tell(f"{name}: after its call nothing but an end token may come", not others, [words.decode([n]) for n in others[:8]])
print("bad", bad)
