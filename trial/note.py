import sys
p = "callables/process/serve.py"
s = open(p).read()
a = "            sequences.step(mode, line.words(size))\n"
assert s.count(a) == 1
s = s.replace(a, '            batch = line.words(size)\n            with open("/tmp/trial-messages", "a") as f:\n                f.write(json.dumps([time.time(), whole, list(batch)]) + "\\n")\n            sequences.step(mode, batch)\n')
b = "(min(limits[0] * limits[1], FAILED), 1)"
assert s.count(b) == 1
s = s.replace(b, "(int(os.environ.get('TRIAL_WHOLE') or min(limits[0] * limits[1], FAILED)), 1)")
open(p, "w").write(s)
