"""Asks vLLM's own renderer and our worker what prompt they make of messages with several text parts."""
import json, shutil, signal, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path
from tokenizers import Tokenizer

image, tokenizer, port = sys.argv[1], Tokenizer.from_file(sys.argv[2]), int(sys.argv[3])
root = Path(__file__).resolve().parent.parent


def t(*texts):
    return [{"type": "text", "text": x} for x in texts]


def user(content):
    return [{"role": "user", "content": content}]


CASES = [
    ("a plain text, for comparison", user("end\nNext")),
    ("two parts", user(t("end", "Next"))),
    ("three parts, the middle one empty", user(t("end", "", "Next"))),
    ("three parts, the first one empty", user(t("", "end", "Next"))),
    ("three parts, the last one empty", user(t("end", "Next", ""))),
    ("the first part ends with a line break", user(t("end\n", "Next"))),
    ("the second part begins with a space", user(t("end", " Next"))),
    ("two parts in a system message", [{"role": "system", "content": t("end", "Next")}, *user("Hi")]),
    ("two parts in an earlier assistant turn", [*user("Hi"), {"role": "assistant", "content": t("end", "Next")}, *user("Go")]),
    ("one part", user(t("end"))),
    ("one empty part", user(t(""))),
    ("two empty parts", user(t("", ""))),
    ("an empty text", user("")),
    ("an empty list", user([])),
    ("two system messages at the start", [{"role": "system", "content": "One"}, {"role": "system", "content": "Two"}, *user("Hi")]),
    ("a system message later on", [*user("Hi"), {"role": "assistant", "content": "Yes"}, {"role": "system", "content": "Two"}, *user("Go")]),
    ("a developer message", [{"role": "developer", "content": "One"}, *user("Hi")]),
]


def post(url, body):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=120) as a:
            return a.status, json.loads(a.read())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]


def ids_of(x):
    if isinstance(x, dict):
        for k in ("prompt_token_ids", "token_ids"):
            if isinstance(x.get(k), list):
                return x[k]
        x = list(x.values())
    if isinstance(x, list):
        for y in x:
            if (got := ids_of(y)) is not None:
                return got
    return None


place = Path(tempfile.mkdtemp()) / "image"
shutil.copytree(image, place)
(place / "offline.verdict").chmod(0o755)
log = place / "calls"
command = {"command": ["python3", str(root / "callables/process/serve.py"), str(root / "trial/said.py")], "log": str(log)}
(place / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps(command), "trusted"]))
(place / "conf.json").write_text(json.dumps({"port": 18390}))
ours = subprocess.Popen([root / "serve", place, place / "conf.json"], stdout=subprocess.PIPE, text=True)
assert "ready" in ours.stdout.readline()
for shown, (name, messages) in enumerate(CASES):
    status, said = post(f"http://127.0.0.1:{port}/v1/chat/completions/render", {"model": "Qwen/Qwen3-0.6B", "messages": messages, "max_tokens": 1, "chat_template_kwargs": {"enable_thinking": False}})
    if shown == 0:
        print("what vLLM's renderer sends:", json.dumps(said)[:900])
    theirs = ids_of(said) if status == 200 else None
    log.write_text("")
    status_2, said_2 = post("http://127.0.0.1:18390/v1/chat/completions", {"messages": messages, "max_tokens": 1})
    calls = [json.loads(l) for l in log.read_text().splitlines()]
    mine = max((h + x for h, x, _ in calls), key=len) if status_2 == 200 and calls else None
    print(f"\n== {name}: {'the same' if theirs is not None and theirs == mine else 'DIFFERENT'}")
    for who, ids, why in (("vLLM", theirs, (status, said)), ("ours", mine, (status_2, said_2))):
        if ids is None:
            print(f"{who}: {why}"[:420])
        else:
            print(f"{who}: {tokenizer.decode(ids, skip_special_tokens=False)!r}\n      {ids}")
ours.send_signal(signal.SIGINT)
print("\nexit of our worker", ours.wait(30))
