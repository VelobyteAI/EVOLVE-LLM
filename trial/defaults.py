import json, sys, urllib.request
from tokenizers import Tokenizer
port, tokenizer = sys.argv[1], Tokenizer.from_file(sys.argv[2])
for name, more in [("nothing said", {}), ("enable_thinking true", {"chat_template_kwargs": {"enable_thinking": True}}), ("enable_thinking false", {"chat_template_kwargs": {"enable_thinking": False}}),
                   ("temperature null", {"temperature": None}), ("temperature 0", {"temperature": 0}), ("top_p 0.5 alone", {"top_p": 0.5})]:
    body = json.dumps({"model": "Qwen/Qwen3-0.6B", "messages": [{"role": "user", "content": "Hi"}], **more}).encode()
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions/render", body, {"Content-Type": "application/json"}), timeout=120) as a:
        got = json.loads(a.read())
    p = got["sampling_params"]
    print(f"{name}: {tokenizer.decode(got['token_ids'], skip_special_tokens=False)!r}\n    {({k: p.get(k) for k in ('temperature', 'top_p', 'top_k', 'min_p', 'repetition_penalty', 'max_tokens', 'stop_token_ids', 'seed')})}")
