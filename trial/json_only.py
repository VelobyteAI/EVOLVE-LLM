"""Only replies under schemas, more than fit: a text that was given back is taken up again in the middle of its JSON. The masks are the vLLM callable's own, the choice among the allowed tokens is made up."""
import collections, concurrent.futures, json, os, random, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path

import jsonschema

image, model, damage = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ""
here = Path(__file__).resolve().parent
root = here.parent
_argv, sys.argv = sys.argv, ["tools.py", image, image, "1", "7"]
exec(compile((here / "tools.py").read_text().split("(A, _), (B, place) = start(")[0], str(here / "tools.py"), "exec"))
damage = _argv[3] if len(_argv) > 3 else ""
PORT, WHOLE, CONTEXT = 18379, 1280, 1024


def schema(n):
    r = random.Random(n)
    names = r.sample(["name", "price", "kind", "colour", "place", "count", "note", "year", "size", "owner"], 3)
    kinds = [{"type": "string", "maxLength": r.choice([8, 12, 16])}, {"type": "integer", "minimum": 0, "maximum": r.choice([99, 1000, 5000])}, {"type": "string", "enum": r.sample(["red", "green", "small", "large", "old", "new", "rare", "north"], 3)}]
    r.shuffle(kinds)
    least = r.randrange(12, 17)
    item = {"type": "object", "properties": dict(zip(names, kinds)), "required": names, "additionalProperties": False}
    listed = r.choice(["items", "things", "rows", "entries"])
    return {"type": "object", "properties": {"title": {"type": "string", "maxLength": 20}, listed: {"type": "array", "minItems": least, "maxItems": least + 3, "items": item}}, "required": ["title", listed], "additionalProperties": False}


SCHEMAS = [schema(n) for n in range(24)]


def ask(n, stream):
    b = {"messages": [{"role": "user", "content": f"List number {n}, please."}], "max_tokens": 800, "stream": stream, "response_format": {"type": "json_schema", "json_schema": {"name": "it", "strict": True, "schema": SCHEMAS[n]}}}
    return read(send(PORT, http(json.dumps(b))))[:4]


place = Path(tempfile.mkdtemp()) / "image"
shutil.copytree(image, place)
(place / "offline.verdict").chmod(0o755)
config = {"command": [sys.executable, str(root / "callables/process/serve.py"), str(here / "shared_model.py")], "budget": 65536, "draw": 16, "scripts": str(place), "log": str(place / "seen"), "whole": WHOLE, "masked": model, **({"damaged": "anew"} if damage else {})}
(place / "callable.conf").write_text("\n".join([str(root / "build/callables/process.so"), json.dumps(config), "trusted"]))
(place / "conf.json").write_text(json.dumps({**conf, "port": PORT, "capacity": 16, "context": CONTEXT, "max_tokens": 900}))
server = subprocess.Popen([root / "serve", place, place / "conf.json"], stdout=subprocess.PIPE, stderr=open(place / "err", "w"), text=True)
while (line := server.stdout.readline()) and not line.startswith("ready"):
    pass
if not line:
    sys.exit("did not start: " + (place / "err").read_text()[-2500:])
seen, wrong, shown, why = collections.Counter(), collections.Counter(), 0, collections.Counter()


def tell(kind, ok, *what):
    global shown
    seen[kind] += 1
    if not ok:
        wrong[kind] += 1
        shown += 1
        if shown <= 3 and not damage:
            print("DIFFERENT", kind, *(str(w)[-700:] for w in what), sep="\n    ")


def right(got, n):
    if got[0] != 200 or got[3] != "stop":
        return False
    try:
        jsonschema.validate(json.loads(got[1], strict=False), SCHEMAS[n])
        try:
            json.loads(got[1])
        except ValueError:
            seen["a control character stands in a text as it is, which the mask allows"] += 1
        return True
    except (ValueError, jsonschema.ValidationError) as e:
        why[str(e)[:160].replace("\n", " ")] += 1
        return False


def counted():
    for _ in range(25):
        send(PORT, http(json.dumps({"messages": [{"role": "user", "content": "hi"}], "max_tokens": 1})))
    return json.loads((place / "seen").read_text())


try:
    began = time.monotonic()
    alone = [ask(n, False) for n in range(len(SCHEMAS))]
    for n, one in enumerate(alone):
        tell("alone: right by its schema", right(one, n), one)
    print(f"alone {time.monotonic() - began:.0f} s, {[len(ids_of(one[1])) for one in alone if one[0] == 200]} tokens")
    quiet = counted()
    order = [(n, stream) for turn in range(3) for n in range(len(SCHEMAS)) for stream in (False, True)]
    random.Random(1).shuffle(order)
    began = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(32) as pool:
        got = list(pool.map(lambda x: ask(*x), order))
    for (n, stream), one in zip(order, got):
        tell("all at once: as alone", one == alone[n], one, alone[n])
        tell("all at once: right by its schema", right(one, n), one)
    counts = counted()
    print(f"all at once {time.monotonic() - began:.0f} s")
finally:
    server.send_signal(signal.SIGINT)
    code = server.wait(120)
middle = counts["resumed inside JSON"] - quiet["resumed inside JSON"]
print("quiet", quiet)
for text, n in why.most_common(12):
    print("  ", n, ascii(text))
print("then ", counts)
for kind in sorted(seen):
    print(f"{seen[kind]:6} {kind}" + (f"   DIFFERENT {wrong[kind]}" if wrong[kind] else ""))
fine = code == 0 and quiet["resumed"] == 0 and middle >= 20 and bool(wrong) == bool(damage)
print(f"exit {code}, {middle} JSON texts of {len(order)} replies taken up again in the middle,", "RIGHT" if fine else "NOT RIGHT")
if not fine:
    print("\n".join(l for l in (place / "err").read_text().split("\n") if "INFO" not in l and "WARN" not in l)[-1500:])
sys.exit(0 if fine else 1)
