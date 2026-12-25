import json
turns = json.load(open("/tmp/trial-turns"))
held, rows = {}, []
ahead = guessed = 0
for line in open("/tmp/trial-messages"):
    when, whole, words = json.loads(line)
    before, at, given, begun, runs, named = sum(held.values()), 0, [], 0, 0, False
    while at + 6 <= len(words) and words[at] != 4294967295:
        sequence, source, keep, count, draw, want = words[at:at + 6]
        if count == 0:
            given.append(held.pop(sequence, 0))
        else:
            held[sequence] = keep + count + draw
            runs += 1
            named = named or any(w >= 2147483648 for w in words[at + 6:at + 6 + count])
            guessed += want > 1
            begun += count > 1
        at += 6 + count
    ahead += named
    rows.append((when, whole, before, sum(held.values()), given, begun, runs))
print("REAL most tokens held at once:", max(r[3] for r in rows), "of", rows[-1][1], "in", len(rows), "messages")
for name, start, ends in turns:
    mine = [r for r in rows if start <= r[0] <= max(ends)]
    waiting = [(sum(e > r[0] for e in ends) - r[6], r) for r in mine]
    back = [(b, r[2]) for r in mine for b in r[4]]
    first = mine[1][0] if len(mine) > 1 else 0
    late = sum(r[5] for r in mine if r[0] > first)
    print(f"REAL {name}: {len(mine)} messages; most held {max(r[3] for r in mine)}; at most {max(r[6] for r in mine)} run at once; texts given back {len(back)}, "
          f"with {sorted(h for _, h in back)[:1]} to {sorted(h for _, h in back)[-1:]} tokens held just before; "
          f"questions that began after the second message {late}; messages while a question waited with a sequence free {sum(w > 0 and r[6] < 16 for w, r in waiting)}, at most {max(w for w, _ in waiting)} waiting")
print("REAL messages sent while the call before was out:", ahead, "; entries with a guess:", guessed)
