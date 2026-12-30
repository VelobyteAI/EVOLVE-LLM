# A back that ranks its questions

`ranked order worth budget share` always takes the oldest question into a call and adds others by `order`, lowest first, while the tokens to read fit in `budget`; a longer prompt waits until it is the oldest. With fewer than `share` tokens stored, a question sits out if one in the call begins with the same `share`; 0 turns that off. The text that `worth` puts lowest is given up. Prompts go whole, one call at a time.

## An empty sequence comes first

A new question takes an empty sequence if there is one, whatever the score of the sequences says. That costs nobody a stored text. The score only decides between sequences that hold one.

## An empty sequence comes first

A new question takes an empty sequence if there is one, whatever the score of the sequences says. That costs nobody a stored text. The score only decides between sequences that hold one.

## What a running question looks like to a score

A running question has one token that is not computed yet. So `shortest_prefill` ranks it ahead of any new question that has more to compute. A new question whose text is already stored lacks one token too, and may then take the running one's place. [`begun_first`](../begun_first) around the order puts the running one first. As long as the running questions fill every place, a new one waits until one of them ends. `take_turns` ranks by how many calls a question has waited, so a new one comes in soon, and a running one gives up its sequence for it and is computed again.

## When a prompt is stored whole

A score sees how many tokens of a question are stored, and that may be all of them, for instance when the same prompt is asked again. The length less the stored part is then 0, although a call always computes at least one token. Rank by it, but never take 0 for "nothing to do".

## The budget, and long prompts

`budget` bounds the tokens that a call has to compute. A question joins only if all its tokens that aren't stored yet still fit. Only the oldest question goes in whatever its length.

So a prompt with more new tokens than the budget never goes beside another question. It waits until it is the oldest, which it becomes, since [nothing gets ahead of it in the list](../coalesce_skip/specs/Counting.antt) when a call lands (`flight_ahead_le`), and long prompts with different beginnings are answered one after another, however many sequences are free. Prompts that begin alike don't show this, because most of their tokens are stored.

* **`budget_max` with `cut_guessing`** if many clients send long prompts. It cuts them, so the size of the pieces bounds the call and not the budget, and running replies go on beside them.
* **`budget_max`** with whole prompts, as in `guessing` and `advised`, only for few clients. Nobody waits for the budget, but nothing bounds a call either: while one runs, new prompts gather, and the next call takes them all. Running replies stand still that long, and the call may be more than the device can hold.
* **`budget_512`** only if no prompt has more new tokens than that, or if long prompts may wait.

The same holds for `ranking`, which gives these rules as an adviser.

Cutting doesn't help a long prompt that isn't in the call at all. With `shortest_prefill`, and more open questions than sequences, every shorter question goes first. So a long prompt waits until it is the oldest question, and if it had begun while a sequence was free, it may lose what was computed.

## Questions that begin alike

If two questions begin with the same tokens, it's enough to compute them once. So a question sits out one call if one that is already in the call begins with the same `share` tokens, and fewer than `share` of its own are stored. In the next call it starts from what the other one has computed.

A question that lacks at most one token never waits for that, since there is nothing to save. That holds for a reply that is being written, and also for a new question whose text is all stored but one token. If its twin is in the same call, both compute that one token, which does no harm.

## What to choose

* **`take_turns`** if short questions arrive while long ones run. A new question gets its first text much sooner.
* **`response_ratio`** if long prompts come among many short questions, and the engine lets a question that has begun keep its sequence. A question's rank rises while it waits, so a long prompt gets its turn sooner. The short ones usually wait longer for it. [Its page](../response_ratio) says why another engine may have to read long prompts again.
* **`shortest_prefill`** if the work done counts more than the wait. Every time that `take_turns` gives up a sequence, its text is computed again. With many more questions than sequences that's most of the work.

The replies are the same either way.

## When the count of waiting starts again

An order sees how often a question was passed over. `ranked` and [`ranking`](../ranking) set that count back to 0 as soon as they name a sequence for the question. In [`running_ahead`](../running_ahead#who-keeps-a-sequence) the engine has the last word, and it may not give that sequence, because it belongs to a reply that is in a call. Then the question goes on waiting, and its count starts again.

This hits the question that is first in line, so an order that lets waiting count can let it wait for much longer than its number says. That holds for `stall_guard_order` and `min_deadline_order`, among others. [`owed_turn`](../owed_turn) and [`now_and_then`](../now_and_then) don't use the count.

## Its places

`ranked.order` puts the open questions of a call in line, lowest first; they join while they fit `budget` and a sequence is left. The oldest goes whatever the score. It is asked once a call, also about running replies, and one that isn't let in can lose its sequence. `waited` is 0 again as soon as the question goes; `given` counts the reply's tokens; `cached` may be the whole length, so 0 can be left to compute.

`ranked.worth` says which sequence a question takes if none holds just the start of its text: empty ones first, then the lowest. It is asked once a call about all sequences, also those of replies that don't go in it. `idle` and `age` count calls. `uses` counts each call that changed the text, so also each step of a reply, and starts again at 1 with a new text, not at 0. `wanted` is the most any open question shares.
