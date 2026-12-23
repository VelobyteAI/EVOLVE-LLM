import array, json, os, socket, sys, time, zlib
log = open(sys.argv[1], "w"); step = float(sys.argv[2]); kind = sys.argv[3]; ENDS = os.environ.get("ENDS")
line = socket.socket(fileno=os.dup(0))
def words(n):
    d = bytearray()
    while len(d) < 4 * n:
        g = line.recv(4 * n - len(d))
        if not g: log.flush(); sys.exit(0)
        d += g
    return array.array("I", bytes(d)).tolist()
def reply(s, a): line.sendall(array.array("I", [s, len(a), *a]).tobytes())
seqs, longest, vocab, size = words(4)
d = b""
while len(d) < size: d += line.recv(size - len(d))
reply(0, [1, 0, 1])
LATER, MARK = 1 << 31, 151644
def h(*x): return zlib.crc32(repr(x).encode())
class T:
    __slots__ = ("t", "q", "start")
def ident(t):
    return min((i for i in range(len(t) - 1) if t[i] == MARK and t[i + 1] == 77091), default=None)
def nxt(whole, n):
    # token chosen after the first n tokens
    m = None
    for i in range(n - 1, -1, -1):
        if whole[i] == MARK: m = i; break
    if m is None: return 1000
    q = h(tuple(whole[:m])); k = n - m
    if ENDS and k >= 20 + h(q, "end") % 260: return 151645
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
    for x in t[at:at + 12]:
        if 15 <= x <= 24: out[-1] += str(x - 15)
        elif x == 220 and len(out) == 1: out.append("")
        else: break
    return " ".join(out)
texts = {}; call = 0
while True:
    mode, size = words(2); b = words(size); at = 0; es = []
    while at < len(b) and b[at] != 0xFFFFFFFF:
        s, src, keep, c, dr, w = b[at:at + 6]; es.append((s, src, keep, b[at + 6:at + 6 + c], w)); at += 6 + c
    old = {k: v for k, v in texts.items()}; ans = []; rec = []
    for s, src, keep, tk, w in es:
        base = old.get(src, []); 
        if keep > len(base): sys.exit(f"holds {len(base)} not {keep}")
        tk = [nxt(base, x - LATER) if x >= LATER else x for x in tk]
        whole = base[:keep] + tk; texts[s] = whole
        ans += [nxt(whole, n) for n in range(len(whole) - w + 1, len(whole) + 1)]
        m = ident(whole)
        rec.append([s, src, keep, len(tk), w, asked(whole), len(whole) - m if m is not None else None, len(whole)])
    log.write(json.dumps([call, time.time(), rec]) + "\n"); call += 1
    time.sleep(step); reply(0, ans)
