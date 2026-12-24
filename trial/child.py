import array, json, os, socket, sys, time, zlib
log = open(sys.argv[1], "w"); step = float(sys.argv[2]); kind = sys.argv[3]; ENDS = os.environ.get("ENDS")
line = socket.socket(fileno=os.dup(0))
def words(n):
    d = bytearray()
    while len(d) < 4 * n:
        g = line.recv(4 * n - len(d))
        if not g: log.flush(); sys.exit(0)
        d += g
    return array.array("I", bytes(d))
def reply(s, a): line.sendall(array.array("I", [s, len(a), *a]).tobytes())
seqs, longest, vocab, size = words(4)
d = b""
while len(d) < size: d += line.recv(size - len(d))
MENU = json.dumps({"tag": {"form": "text", "state": "same"}}).encode() if kind == "full" else b""
reply(0, [1, 0, 1, *([seqs, 65536, len(MENU), *MENU] if MENU else [])])
kind = {"full": "fresh", "same": "fresh", "twice": "chats", "even": "guessers", "leave": "mix", "fails": "mix"}.get(kind, kind)
FAILS = sys.argv[3] == "fails"; FAILED = 0xFFFFFFFF
LATER, MARK = 1 << 31, 151644
def h(*x): return zlib.crc32(repr(x).encode())
def heads(t):
    # where the replies in a text begin
    out = []; i = -1
    while True:
        try: i = t.index(77091, i + 1)
        except ValueError: return out
        if i and t[i - 1] == MARK: out.append(i - 1)
END, SPAN = map(int, os.environ.get("ENDS_AT", "20,260").split(","))
def nxt(whole, n):
    # token chosen after the first n tokens
    m = None
    for i in range(n - 1, -1, -1):
        if whole[i] == MARK: m = i; break
    if m is None: return 1000
    q = zlib.crc32(array.array("I", whole[:m]).tobytes()); k = n - m
    if os.environ.get("LENGTHS"):
        # most replies are short, some are long, and a few never end by themselves
        u = h(q, "kind") % 100; last = 20 + h(q, "end") % 180 if u < 70 else 300 + h(q, "end") % 600 if u < 97 or os.environ["LENGTHS"] == "all end" else 1 << 30
        if k >= last: return 151645
    elif ENDS and k >= END + h(q, "end") % SPAN: return 151645
    if kind == "guessers" and os.environ.get("TEXT") == "phrases":
        # six phrases in no order; two and two begin alike and then differ, so a match can go on in two ways
        i = 0; at = k
        while at >= 8 + h(q, "p", h(q, i) % 6) % 7: at -= 8 + h(q, "p", h(q, i) % 6) % 7; i += 1
        p = h(q, i) % 6; return 1000 + (h(q, "head", p // 2, at) if at < 3 else h(q, "tail", p, at)) % 3000
    if kind == "guessers": return 1000 + h(q, k % 9) % 3000
    if kind in ("writers", "chats"):
        name = asked(whole) or "0 0"; who = int(name.split()[0] or 0)
        if kind == "chats" and who < 40: return 15 + (h(q, k // 12, k % 5) if h(q, k // 12) % 2 else h(q, k)) % 10
        if kind == "writers" and who % 2 == 0: return 1000 + h(q, k % 9) % 3000
        if kind == "writers": return 10000 + h(q, k) % 100000
    if kind == "edit" or (kind == "mix" and m > 200):
        base = [x for x in whole[:m] if x < 151643] or [1000]
        blk = k // 40
        if h(q, blk) % 5: return base[(k + 40 * (h(q, blk // 3) % 3)) % len(base)]
        return 1000 + h(q, k) % 3000
    if os.environ.get("PLAIN"): return 10000 + h(q, k) % 100000
    blk = k // 12
    if h(q, blk) % 5 == 0: return 5000 + h(q, k % 12) % 3000
    return 1000 + h(q, k) % 3000
def asked(t):
    # the prompt begins with the client's number and its question's number
    try: at = next(i for i in range(len(t) - 1) if t[i] == 872 and t[i + 1] == 198) + 2
    except StopIteration: return None
    out = [""]
    # a piece can end within the number, and then it would name another question
    if all(15 <= x <= 24 or x == 220 for x in t[at:at + 12]) and len(t) < at + 12: return None
    for x in t[at:at + 12]:
        if 15 <= x <= 24: out[-1] += str(x - 15)
        elif x == 220 and len(out) == 1: out.append("")
        else: break
    return " ".join(out)
sizes = open(sys.argv[1] + ".sizes", "w")
texts = {}; call = 0
while True:
    mode, size = words(2); b = words(size); sizes.write(f"{size}\n"); sizes.flush(); due = time.time() + step; at = 0; es = []
    while at < len(b) and b[at] != 0xFFFFFFFF:
        s, src, keep, c, dr, w = b[at:at + 6]; es.append((s, src, keep, b[at + 6:at + 6 + c].tolist(), w)); at += 6 + c
    old = {k: v for k, v in texts.items()}; ans = []; rec = []
    broken = FAILS and h("call", call) % 200 == 0
    for s, src, keep, tk, w in es:
        if broken or keep > len(old.get(src) or []) and FAILS or FAILED in tk or FAILS and h("entry", call, s) % 4000 == 0:
            # what builds on a failed text fails as well
            q = asked((old.get(src) or [])[:keep] + tk) or asked(old.get(src) or [])
            texts[s] = []; ans += [FAILED] * w; rec.append([s, src, keep, len(tk), w, q, 0, 0, 0, 0, 0, 0, 1]); continue
        base = old.get(src, []); 
        if keep > len(base): sys.exit(f"holds {len(base)} not {keep}")
        named = any(x >= LATER for x in tk); tk = [nxt(base, x - LATER) if x >= LATER else x for x in tk]
        whole = base[:keep] + tk; texts[s] = whole
        said = [nxt(whole, n) for n in range(len(whole) - w + 1, len(whole) + 1)]; ans += said
        right = 0
        while right < w - 1 and whole[len(whole) - w + 1 + right] == said[right]: right += 1
        m = heads(whole[:len(whole) - max(w, 1) + 1])
        rec.append([s, src, keep, len(tk), w, asked(whole), len(whole) - m[-1] if m else 0, len(whole), len(m), right, int(151645 in said[:right + 1]), int(named), 0])
    log.write(json.dumps([call, time.time(), rec]) + "\n"); call += 1
    time.sleep(max(0, due - time.time())); reply(0, ans)
