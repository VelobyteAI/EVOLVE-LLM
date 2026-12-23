import collections, difflib, hashlib, os, re, subprocess, sys
def bodies(path):
    text = subprocess.run(["objdump", "-d", "--no-show-raw-insn", path], capture_output=True, text=True, check=True).stdout
    found, body = [], []
    for line in text.split("\n"):
        if "\t" not in line:
            continue
        word = re.sub(r"<[^>]*>|\s*#.*", "", line.split("\t", 1)[-1])
        body.append(re.sub(r"0x[0-9a-f]+|\b[0-9a-f]{4,}\b", "N", word).strip())
        if body[-1].startswith("ret"):
            found.append((len(body), hashlib.sha256("\n".join(body).encode()).hexdigest()[:12]))
            body = []
    return found
one, two = bodies(sys.argv[1]), bodies(sys.argv[2])
gone, come = collections.Counter(one) - collections.Counter(two), collections.Counter(two) - collections.Counter(one)
print("SAME bytes", *(os.path.getsize(p) for p in sys.argv[1:3]), "pieces", len(one), len(two), "instructions", sum(k[0] for k in one), sum(k[0] for k in two),
      "only spelled", sum(gone.values()), sorted(gone)[-10:], "only live", sum(come.values()), sorted(come)[-10:])
