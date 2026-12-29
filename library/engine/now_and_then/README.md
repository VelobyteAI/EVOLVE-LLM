# Two orders in one

`now_and_then every often rare` is made of two orders: of every `every` answers, `rare` gives one and `often` the rest; with 0 or 1 it is always `rare`. Both see every question all the time. A smaller `every` gives more weight to `rare`. It goes by the number of answers alone, not by who waits, so it doesn't promise a question that only `rare` favours an end to its wait; `owed_turn` keeps the turn longer.

For example, with `(now_and_then.now_and_then 7 shortest_prefill.shortest_prefill first_come.first_come)` short prompts go first, and in every seventh answer the question that came first.

## Choosing the number

**Take an odd one for [`rests_in_order`](../rests_in_order).** It asks its order twice at each arrival and each answer. With an even number `rare` gives only ever the second of the two, and after an answer no call starts by that one if the other call is still out.

## What is proved

* [`One_in`](specs/Lib.antt): whatever was asked before, among the next `every` asks there is one that `rare` answers, as if it had been the only order from the start.
* `Either_order`: every ask is answered as one of the two orders would have answered it alone.
* If both orders put a reply that is being written before new questions, so does this one. See [`Writers_first`](../writers_first/specs/Lib.antt).

## What it doesn't promise

**That a question gets in when `rare` favours it.** Where whoever has a place keeps it, as in [`running_ahead`](../running_ahead#who-keeps-a-sequence) and `rests_in_order`, a place has to be free in just that answer. If none is, `rare` has its next word only `every` answers later. [`owed_turn`](../owed_turn) leaves the word to its second order until the first in line has gone in.
