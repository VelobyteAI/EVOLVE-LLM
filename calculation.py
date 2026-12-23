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
def timed(target, start, load, time, n):
    p, r, out = Timed(target, start), Timed(target, start), []
    for i in range(n):
        k = load(i); piece = start if p.b == 0 else max(sub(p.b, p.beyond), 16); piece = min(20000, piece); p.planned = piece
        room = clip(start) * 2 if r.b == 0 else sub(r.b, r.beyond); r.planned = piece + k + min(20000, sub(sub(room, piece), k))
        sent = r.planned + 4 * k; took = time(i, k, sent); out.append(sent); p.heard(sent, took); r.heard(sent, took)
    return out
def paced(target, start, load, time, n, chunk=16):
    b, out = 0, []
    for i in range(n):
        k = load(i); left = sub(b, k); part = 20000 if b == 0 else min(20000, chunk if left < chunk else left); part = min(part, 512 if b == 0 else 20000)
        sent = k + part; took = time(i, k, sent); out.append(sent); fits = min(sent * target // max(1, took), 4294967295)
        if (sent >= chunk) if b == 0 else (took > target or b // 2 <= sent): b = max(chunk, fits if b == 0 else (b + fits) // 2)
    return out
eight = lambda i: 8
step = lambda i, k, s: 2000 + 40 * s + (3000 if s > 100 else 0)
assert timed(8000, 128, eight, step, 13) == [288, 139, 69, 92, 110, 101, 95, 98, 98, 98, 98, 98, 98]
assert timed(8000, 128, eight, lambda i, k, s: step(i, k, s) + (40000 if i == 30 else 0), 34)[28:] == [98] * 6
assert timed(8000, 64, eight, lambda i, k, s: 2000 + 20 * s + (4000 if 150 <= s <= 180 else 0), 90)[60:72] == [147] * 9 + [186, 223, 249]
print("agrees with three proved examples")
devices = {"step at 100, 8 ms": (8000, step), "40 us a token, 30 ms": (30000, lambda i, k, s: 2000 + 40 * s), "2 us a token, 30 ms": (30000, lambda i, k, s: 5000 + 2 * s)}
for name, (target, time) in devices.items():
    for rule, f in (("timed_cuts", timed), ("paced", paced), ("paced, chunk 64", lambda *a: paced(*a, chunk=64))):
        clean = f(target, 256, eight, time, 2000); print(f"\n{name} | {rule} | without a pause: call 1 {clean[0]}, 200th {clean[199]}, 2000th {clean[1999]}")
        for at in (0, 200):
            for row in (1, 2, 3, 5, 8):
                for value in (60000000,) if row != 2 else (60000000, 200000):
                    o = f(target, 256, eight, lambda i, k, s: value if at <= i < at + row else time(i, k, s), 2000); after = o[at + row:]; goal = clean[199 if at else 1999]
                    back = next((i for i in range(len(after)) if after[i] >= 0.9 * goal and min(after[i:i + 20]) >= 0.85 * goal), None)
                    print(f"  pause at call {at + 1:3}, {row} in a row of {value // 1000:5} ms | smallest after {min(after[:30]):6} | after 20 calls {after[20]:6}, 100 {after[100]:6}, 300 {after[300]:6} | 90 % of usual after {back} calls")
