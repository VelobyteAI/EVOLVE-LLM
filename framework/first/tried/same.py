import collections, hashlib, re, subprocess, sys
def bodies(path):
    text = subprocess.run(["objdump", "-d", "--no-show-raw-insn", path], capture_output=True, text=True, check=True).stdout
    found, body = collections.Counter(), []
    for line in text.split("\n") + [""]:
        if line.startswith(" "):
            word = line.split("\t", 1)[-1]
            body.append(re.sub(r"\s*#.*", "", re.sub(r"<[^>]*>", "", re.sub(r"0x[0-9a-f]+|\b[0-9a-f]{4,}\b", "N", word))).strip())
        elif body:
            found[(len(body), hashlib.sha256("\n".join(body).encode()).hexdigest()[:12])] += 1
            body = []
    return found
one, two = bodies(sys.argv[1]), bodies(sys.argv[2])
size = lambda c: sum(k[0] * n for k, n in c.items())
print("SAME functions", sum(one.values()), sum(two.values()), "instructions", size(one), size(two), "only in one", sorted((one - two).elements())[-12:], "only in two", sorted((two - one).elements())[-12:])
