import re, subprocess, sys, time
from pathlib import Path
W = Path("/tmp/row"); W.mkdir(exist_ok=True)
G = "(guessed_by.guessed_by (fixed_count.fixed_count 16 1) (evenly_cut.evenly_cut 112 3 (second_chance.second_chance 100 16 64 2 (self_suffix.self_suffix 4 8 2 4096))))"
ROW = ["every_ask.every_ask", "(ordered_by.ordered_by shortest_prefill.shortest_prefill)", "(repeats_wait.repeats_wait 64)", "(seated_by.seated_by least_recent.least_recent)",
       "turns_home.turns_home", "while_places_last.while_places_last", G, "first_rides.first_rides", "(lead_piece.lead_piece 256)", "(ordered_by.ordered_by first_come.first_come)", "(shared_out.shared_out 512 112)"]
KINDS = [x for i, x in enumerate(ROW) if i != 9] + ["(draws_all.draws_all 16)", "(few_begin.few_begin 4)", "(piece_at_most.piece_at_most 256)", "(put_off.put_off 64)"]
FLOOR = "(passes.both owners_stay.owners_stay (oldest_goes.oldest_goes 256))"
GUESS = ["(state (drafting.Guesses (self_suffix.self_suffix 4 8 2 4096)))"]
def chain(row): return row[0] if len(row) == 1 else f"(passes.and_then {row[0]} {chain(row[1:])})"
def last(row): return f"(passes.and_then {chain(row[:-1])} {row[-1]})"
def whole(row): return f"(passes.under {FLOOR} {last(row)})"
def states(row): return GUESS + [f"(state (passes.Passes {chain(row[i:-1])}))" for i in range(len(row) - 2, -1, -1)] + [f"(state (passes.Passes {last(row)}))"] + [f"(state (passes.Passes {whole(row)}))"]
def log(row): return "(log " + " ".join([*states(row), f"(bind row {whole(row)})"]) + ")"
def engine(row):
    think = f"(by_passes.by_passes (enough_ahead.enough_ahead 90) {whole(row)} 4294967295)"
    return "(log " + " ".join([*states(row), f"(state (running_ahead.Thinks {think}))", "(state (serving.Told dialect (narrowed.narrowed ground)))", "(state (contract.Narrowed ground (narrowed.narrowed ground)))",
        f"(bind engine (joint.together serving.Client serving.Handle packing.Channel (hosting.hosting dialect (conversing.chat_reader dialect book menu) (hosting.wire_cover (hosting.model_name dialect))) (running_ahead.ahead_by ground {think})))"]) + ")"
put = [ROW[:i] + [k] + ROW[i:] for i in range(12) for k in KINDS]
out = [ROW[:i] + ROW[i+1:] for i in range(11)]
swap = [ROW[:i] + [ROW[i+1], ROW[i]] + ROW[i+2:] for i in range(10)]
def unique(rows):
    seen = {tuple(ROW)}; return [r for r in rows if tuple(r) not in seen and not seen.add(tuple(r))]
fixed = lambda rows: [r for r in rows if r[0] == ROW[0] and r[-1] == ROW[-1] and r.count(ROW[0]) == 1 and r.count(ROW[-1]) == 1]
def one(r): return [r[:i] + [k] + r[i:] for i in range(len(r)+1) for k in KINDS], [r[:i] + r[i+1:] for i in range(len(r))], [r[:i] + [r[i+1], r[i]] + r[i+2:] for i in range(len(r)-1)]
print("kinds of pass", len(KINDS))
for n, rows in (("put in", put), ("left out", out), ("swapped", swap)): print(n, len(rows), "different", len(unique(rows)), "with every_ask first and shared_out last", len(unique(fixed(rows))))
near = []
for i in range(12):
    for a in KINDS:
        near += [ROW[:i] + [a, b] + ROW[i:] for b in KINDS]
        near += [ROW[:i] + [a] + ROW[i+1:], ROW[:i] + [a] + ROW[i+2:]]
        near += [ROW[:i] + [ROW[i], a] + ROW[i+2:]] if i < 10 else []
for i in range(9):
    a, b, c = ROW[i:i+3]
    near += [ROW[:i] + x + ROW[i+3:] for x in ([b, c, a], [c, a, b], [c, b, a])]
near += [ROW[:i] + ROW[i+2:] for i in range(10)]
allone = {tuple(r) for r in put + out + swap}
print("two steps that touch, different", len([r for r in unique(near) if tuple(r) not in allone]), "with the ends kept", len([r for r in unique(fixed(near)) if tuple(r) not in allone]))
both = {tuple(q) for r in unique(fixed(put+out+swap)) for part in one(r) for q in fixed(part)} - allone - {tuple(ROW)}
print("any two steps, ends kept", len(both))
NEW = "new_pass"
(W/"problem").write_text("(problem (inputs (ground contract.Ground)) (params (row passes.Pass)) (require (passes.Passes row)) (yield row passes.Pass) (ensure (passes.Passes result)) (promise total))")
(W/"term").write_text(whole(ROW)); (W/"swapped").write_text(whole(swap[2])); (W/"left").write_text(whole(out[2]))
(W/"hole").write_text(whole(ROW[:5] + [NEW] + ROW[5:]))
(W/"row-log").write_text(log(ROW))
(W/"engine-log").write_text(engine(ROW))
singles = unique(put + out + swap)
wrong = log(ROW).replace("while_places_last.while_places_last", "shortest_prefill.shortest_prefill")
(W/"one").write_text(f"(ask standing {log(ROW)})\n")
(W/"bare").write_text(f"(ask standing (log (bind row {whole(ROW)})))\n")
(W/"mixed").write_text(f"(ask standing {log(swap[2])} {wrong})\n")
(W/"all").write_text("(ask standing " + " ".join(map(log, singles)) + ")\n")
(W/"all-engine").write_text("(ask standing " + " ".join(map(engine, singles)) + ")\n")
print("singles", len(singles), "bytes of all logs", (W/"all").stat().st_size)
