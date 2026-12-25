import json, sys
import xgrammar as xgr
from transformers import AutoTokenizer

words = AutoTokenizer.from_pretrained(sys.argv[1])
info = xgr.TokenizerInfo.from_huggingface(words, vocab_size=151936)
compiler = xgr.GrammarCompiler(info)
STOPS = [151645, 151643]


def tag(name):
    return '{"type": "tag", "begin": "<tool_call>\\n{\\"name\\": \\"' + name + '\\", \\"arguments\\": ", "content": {"type": "json_schema", "json_schema": {"type": "object"}}, "end": "}\\n</tool_call>"}'


MUST, MAY = '"tags_with_separator", "separator": "\\n", "at_least_one": true', '"triggered_tags", "triggers": ["<tool_call>"]'


def rule(kind, once, names):
    return '{"type": "structural_tag", "format": {"type": ' + kind + ', "stop_after_first": ' + json.dumps(once) + ', "tags": [' + ", ".join(map(tag, names)) + "]}}"


def call(name, arguments):
    return '<tool_call>\n{"name": "' + name + '", "arguments": ' + arguments + "}\n</tool_call>"


def goes(text, reply):
    """How far a reply gets: whether each token passes, and whether it may end there."""
    m = xgr.GrammarMatcher(compiler.compile_structural_tag(text), override_stop_tokens=STOPS)
    ids = words(reply, add_special_tokens=False)["input_ids"]
    for n, t in enumerate(ids):
        if not m.accept_token(t):
            return f"stops at {words.decode(ids[n:n + 3])!r}"
    return "ends" if m.accept_token(151645) else "goes on"


A, B, X = call("get_time", '{"zone": "Asia/Tokyo"}'), call("f", '{"a": [1, {"b": "}"}], "c": "큰"}'), call("g", "{}")
if __name__ == "__main__":
    bad = 0
    for name, text, reply, want in (
        ("required: one call", rule(MUST, False, ["get_time", "f"]), A, "ends"),
        ("required: two calls", rule(MUST, False, ["get_time", "f"]), A + "\n" + B, "ends"),
        ("required: no arguments", rule(MUST, False, ["get_time", "f"]), call("f", "{}"), "ends"),
        ("required: text", rule(MUST, False, ["get_time", "f"]), "Sure, I can", "stops"),
        ("required: nothing", rule(MUST, False, ["get_time", "f"]), "", "goes on"),
        ("required: a tool that isn't there", rule(MUST, False, ["get_time", "f"]), X, "stops"),
        ("required: arguments that are no object", rule(MUST, False, ["get_time", "f"]), call("f", '"x"'), "stops"),
        ("required: half a call", rule(MUST, False, ["get_time", "f"]), A[:-20], "goes on"),
        ("required, one at most: two", rule(MUST, True, ["get_time", "f"]), A + "\n" + B, "stops"),
        ("named: that one", rule(MUST, True, ["f"]), B, "ends"),
        ("named: another", rule(MUST, True, ["f"]), A, "stops"),
        ("one at most: text", rule(MAY, True, ["get_time", "f"]), "Hello there, 한국어.", "ends"),
        ("one at most: text and a call", rule(MAY, True, ["get_time", "f"]), "I'll look.\n" + A, "ends"),
        ("one at most: two calls", rule(MAY, True, ["get_time", "f"]), A + "\n" + B, "stops"),
        ("one at most: a tool that isn't there", rule(MAY, True, ["get_time", "f"]), X, "stops"),
    ):
        got = goes(text, reply)
        ok = got.startswith(want)
        bad += not ok
        print("ok  " if ok else "BAD ", name, "->", got)
    print("bad", bad)
