# A back that ranks its questions

`ranked` always takes the oldest question into a call. It fills the other places by a score of the questions, and gives up stored texts by a score of the sequences.

## What a running question looks like to a score

A running question has one token that is not computed yet. So `shortest_prefill` ranks it ahead of any new question, however short. As long as the running questions fill every place, a new one waits until one of them ends. `take_turns` ranks by how many calls a question has waited, so a new one comes in soon, and a running one gives up its sequence for it and is computed again.

## The budget, and long prompts

`budget` bounds the tokens that a call has to compute. A question joins only if all its tokens that aren't stored yet still fit. Only the oldest question goes in whatever its length.

So a prompt with more new tokens than the budget never goes beside another question. It waits until it is the oldest, and long prompts with different beginnings are answered one after another, however many sequences are free. Prompts that begin alike don't show this, because most of their tokens are stored.

* **`budget_max`** if whole prompts may be long, as with `guessing` and `advised`. Nobody waits for the budget, but a long prompt holds up the running replies for its call.
* **`budget_max` with `cut_guessing`**, which cuts prompts, so that the size of the pieces bounds the call and not the budget.
* **`budget_512`** only if no prompt has more new tokens than that, or if long prompts may wait.

The same holds for `ranking`, which gives these rules as an adviser.

## What to choose

* **`take_turns`** if short questions arrive while long ones run. A new question gets its first text much sooner.
* **`shortest_prefill`** if the work done counts more than the wait. Every time that `take_turns` gives up a sequence, its text is computed again. With many more questions than sequences that's most of the work.

The replies are the same either way.
