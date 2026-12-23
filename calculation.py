sub = lambda a, b: max(0, a - b)
clip = lambda n: min(n, 1048576)
class Timed:
    def __init__(s, target, start): s.t, s.start = target, start; s.b = s.good = s.bad = s.calm = s.slows = s.tried = s.planned = s.beyond = 0
    def made(s, *v): s.b, s.good, s.bad, s.calm, s.slows, s.tried = v
    def heard(s, sent, took):
        if not sent: return
        s.beyond = sub(sent, s.planned); mid = lambda g, b: (clip(g) + clip(b)) // 2 if clip(g) + 4 < clip(b) else g
        fits = clip(clip(sent) * s.t // max(1, took)); near = fits if s.b == 0 else (clip(s.b) + fits) // 2
        if took > s.t:
            if sent <= s.good:
                if s.slows == 0: s.made(s.b, s.good, s.bad, 0, 1, 0)
                elif s.slows == 1: s.made(max(min(near, mid(sent // 2, sent)), 16), sent // 2, sent, 0, 2, 0)
                else: s.made(max(min(near, sent // 2), 16), sent // 2, sent, 0, 2, 0)
            else:
                if sent <= 16: bad = s.bad
                else:
                    low = sent if s.bad == 0 or sent < s.bad else s.bad; bad = s.tried if s.tried and s.tried < low else low
                nxt = mid(s.good, bad) if s.slows < 2 else s.good
                s.made(max(near if bad == 0 else min(near, nxt), 16), s.good, bad, 0, 1 if s.slows == 0 else 2, 0)
            return
        good = max(s.good, sent); bad = 0 if s.bad <= max(s.good, sent) or (s.tried and s.tried <= sent) else s.bad
        if clip(sent) * 2 < s.b: s.made(s.b, good, bad, s.calm, 0, 0 if bad == 0 else s.tried); return
        if bad == 0: s.made(max(near, 16), good, 0, 0, 0, 0)
        elif s.calm < 63: s.made(max(min(near, mid(good, bad)) if s.tried == 0 else mid(good, bad), 16), good, bad, s.calm + 1, 0, s.tried)
        else: w = clip(bad) + clip(bad) // 2; s.made(max(mid(good, w), 16), good, w, 0, 0, bad)
def timed(target, start, load, time, n, rule=lambda: (lambda sent: False)):
    p, r, out = Timed(target, start), Timed(target, start), []; held = rule()
    for i in range(n):
        k = load(i); piece = start if p.b == 0 else max(sub(p.b, p.beyond), 16); piece = min(20000, piece); p.planned = piece
        room = clip(start) * 2 if r.b == 0 else sub(r.b, r.beyond); r.planned = piece + k + min(20000, sub(sub(room, piece), k))
        sent = r.planned + 4 * k; took = time(i, k, sent); out.append((sent, took))
        if not held(sent): p.heard(sent, took); r.heard(sent, took)
    return out

def count(n):
    def new():
        left = [n]
        def f(sent):
            left[0] -= 1; return left[0] >= 0
        return f
    return new
def larger(n, num, den, first=0):
    def new():
        big, left, k = [0], [0], [first]
        def f(sent):
            if sent * den > big[0] * num: big[0] = sent; left[0] = n
            k[0] -= 1; left[0] -= 1; return left[0] >= 0 or k[0] >= 0
        return f
    return new
rules = {"today": count(0), "count 1": count(1), "count 3": count(3), "count 8": count(8), "first of any larger": larger(1, 1, 1), "first of a quarter larger": larger(1, 5, 4), "first of double": larger(1, 2, 1), "count 3 and a quarter larger": larger(1, 5, 4, 3), "two of a quarter larger": larger(2, 5, 4)}
eight = lambda i: 8
def cold(kind, base):
    def new():
        seen = set()
        def time(i, k, s):
            b = s.bit_length() if kind != "sizes of 512" else (s.bit_length() if s < 512 else 100 + s // 512); fresh = b not in seen; seen.add(b)
            extra = {"warm": False, "first call": i == 0, "first three": i < 3, "first five": i < 5}.get(kind, fresh)
            return base(i, k, s) + (1000000 if extra else 0)
        return time
    return new
devices = {"2 us a token, 30 ms": (30000, lambda i, k, s: 5000 + 2 * s), "40 us, 30 ms": (30000, lambda i, k, s: 2000 + 40 * s), "step at 100, 8 ms": (8000, lambda i, k, s: 2000 + 40 * s + (3000 if s > 100 else 0))}
for name, (target, base) in devices.items():
    goal = min(x for x, _ in timed(target, 128, eight, cold("warm", base)(), 1500)[1000:])
    print("\n" + name, "| usual size", goal, "| calls until 90 % of it (tokens in the first 100 calls; warm: calls over the target in the first 100)")
    for rn, rule in rules.items():
        cells = []
        for kind in ("warm", "first call", "first three", "first five", "doubles", "sizes of 512"):
            o = timed(target, 128, eight, cold(kind, base)(), 1500, rule); x = [a for a, _ in o]
            b = next((i for i in range(1400) if x[i] >= 0.9 * goal and min(x[i:i + 20]) >= 0.85 * goal), 1500)
            cells.append(f"{kind} {b} ({sum(x[:100])}" + (f"; {sum(t > target for _, t in o[:100])}" if kind == "warm" else "") + ")")
        print(f"  {rn:29}", " | ".join(cells))
flat = devices["2 us a token, 30 ms"][1]
for n in (1, 3): print("example count", n, [x for x, _ in timed(30000, 128, eight, lambda i, k, s: flat(i, k, s) + (60000000 if i == 0 else 0), 20, count(n))])
