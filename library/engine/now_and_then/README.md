# Two orders in one

`now_and_then every often rare` is made of two orders: of every `every` answers, `rare` gives one and `often` the rest; with 0 or 1 it is always `rare`. Both see every question all the time. A smaller `every` gives more weight to `rare`. It goes by the number of answers alone, not by who waits, so it doesn't promise a question that only `rare` favours an end to its wait; `owed_turn` keeps the turn longer.

For example, `(now_and_then.now_and_then 7 shortest_prefill.shortest_prefill first_come.first_come)` lets short prompts go first, and now and then the question that came first. So a long prompt isn't only let in when all older replies are done.

**It's the cheap one of two.** On an ordinary day the short questions hardly wait longer for it. But it only helps a long one now and then. [`owed_turn`](../owed_turn) also holds where this one misses, and there the short ones pay noticeably.

## Choosing the number

* **A smaller number** helps long prompts more, and short ones wait longer. With 0 or 1, `rare` answers every ask.
* **Take an odd one.** On a made-up model, an engine with one call at a time gave a long question no turn with 8 and with 16, and did with 7 and 9.

## What is proved

* [`One_in`](specs/Lib.antt): whatever was asked before, among the next `every` asks there is one that `rare` answers, as if it had been the only order from the start.
* `Either_order`: every ask is answered as one of the two orders would have answered it alone.
* If both orders put a reply that is being written before new questions, so does this one. See [`Writers_first`](../writers_first/specs/Lib.antt).

## What it doesn't promise

**An end to long waits.** It is a share of the asks. A question gets in only if a sequence is free in just the ask that `rare` answers. If many more questions keep coming than the engine can take, it is a weak limit, and a long prompt may still wait for a long time. `owed_turn` keeps the turn until the first in line has gone in.

It was tried on a made-up model, not on a card.
