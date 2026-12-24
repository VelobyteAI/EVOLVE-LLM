import collections, re, subprocess, sys
def functions(path):
    text = subprocess.run(["objdump", "-d", "--no-show-raw-insn", "-j", ".rattle.text", path], capture_output=True, text=True, check=True).stdout
    out, name = {}, None
    for line in text.split("\n"):
        found = re.match(r"^[0-9a-f]+ <(.*)>:$", line)
        if found:
            name = found[1].replace("worker::start::", "worker::"); out.setdefault(name, []); continue
        if name and "\t" in line:
            body = line.split("\t", 1)[1].replace("worker::start::", "worker::")
            body = re.sub(r"\b[0-9a-f]+ <", "<", body)
            body = re.sub(r"-?0x[0-9a-f]+\(%rip\)", "(%rip)", body)
            out[name].append(re.sub(r"\s+", " ", body).strip())
    return {k: [x for x in v if not re.match(r"^(nop|data16|cs nop|xchg %ax,%ax|int3)", x)] for k, v in out.items()}
a, b = functions(sys.argv[1]), functions(sys.argv[2])
same = [k for k in a if k in b and a[k] == b[k]]
print(f"TWO functions: {len(a)} and {len(b)}, same name {len(set(a) & set(b))}, same instructions {len(same)}")
print("TWO only before:", sorted(set(a) - set(b))[:20]); print("TWO only after:", sorted(set(b) - set(a))[:20])
for k in a:
    if k in b and a[k] != b[k]:
        at = next((i for i, (x, y) in enumerate(zip(a[k], b[k])) if x != y), min(len(a[k]), len(b[k])))
        print(f"TWO differs {k}: {len(a[k])} and {len(b[k])} instructions, first at {at}: {a[k][at:at+1]} against {b[k][at:at+1]}")
