import json, os, shutil, signal, socket, subprocess, sys, tempfile
from pathlib import Path
root = Path(__file__).resolve().parent.parent
conf = json.loads(Path(os.environ["SERVE_CONFIG"]).read_text())
place = Path(tempfile.mkdtemp()) / "image"
shutil.copytree(sys.argv[1], place)
(place / "offline.verdict").chmod(0o755)
end = json.loads((Path(conf["assets"]).expanduser() / "generation_config.json").read_text())["eos_token_id"]
config = {"command": ["python3", str(root / "callables/process/serve.py"), str(root / "trial/model.py")], "end": end[0] if isinstance(end, list) else end, "log": str(place / "seen")}
(place / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps(config), "trusted"]))
(place / "conf.json").write_text(json.dumps({**conf, "port": 8123}))
(place / "seen").touch()
p = subprocess.Popen([root / "serve", place, place / "conf.json"], stdout=subprocess.PIPE, stderr=open(place / "err", "w"), text=True)
if not any(line.startswith("ready") for line in iter(p.stdout.readline, "")):
    sys.exit("did not start: " + (place / "err").read_text()[-800:])


def ask(body):
    body = body.encode()
    with socket.create_connection(("127.0.0.1", 8123), timeout=60) as s:
        s.sendall(b"POST /v1/chat/completions HTTP/1.1\r\nHost: a\r\nContent-Length: %d\r\n\r\n" % len(body) + body)
        out = b""
        while got := s.recv(65536):
            out += got
    head, _, said = out.partition(b"\r\n\r\n")
    return int(head.split()[1]), said.decode()


INT = '{"type": "integer", %s}'
IN = '{"type": "object", "properties": {"n": {"type": "integer", %s}}, "required": ["n"]}'
WORDS = [("none", None, 200), ("not", '"not": {"const": 7}', 200), ("if/then", '"if": {"minimum": 5}, "then": {"maximum": 9}', 200), ("misspelt", '"minimun": 5', 200),
         ("multipleOf", '"multipleOf": 5', 400), ("uniqueItems", '"uniqueItems": true', 400), ("contains", '"contains": {}', 400), ("minContains", '"minContains": 1', 400), ("maxContains", '"maxContains": 1', 400),
         ("multipleOf, one letter escaped", '"multipleO\\u0066": 5', 200)]
bad = 0
for name, word, expected in WORDS:
    for form in (INT, IN):
        for strict in ("", '"strict": true, ', '"strict": false, '):
            schema = form % word if word else (form.replace(", %s", "") if form is INT else form.replace(", %s}}", "}}"))
            value = '{"type": "json_schema", "json_schema": {"name": "x", %s"schema": %s}}' % (strict, schema)
            json.loads(value)
            before = len((place / "seen").read_text().splitlines())
            status, said = ask('{"messages": [{"role": "user", "content": "a number"}], "max_tokens": 8, "response_format": %s}' % value)
            seen = [json.loads(line)[0] for line in (place / "seen").read_text().splitlines()[before:]]
            reached = bool(seen) and all(one == value for one in seen)
            right = status == expected and reached == (expected == 200) and (reached or not seen)
            bad += not right
            print("RESULT", "ok  " if right else "BAD ", status, "reached the callable as written" if reached else "never reached it", "|", name, "|", "at the top" if form is INT else "one deeper", "|", strict or "no strict")
            if status == 400 and form is INT and not strict or not right:
                print("RESULT      ", said[:300])
p.send_signal(signal.SIGTERM)
p.wait(20)
print("RESULT bad", bad)
sys.exit(bool(bad))
