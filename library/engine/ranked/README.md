# A back that ranks its questions

`ranked` always takes the oldest question into a call. It fills the other places by a score of the questions, and gives up stored texts by a score of the sequences.

## What a running question looks like to a score

A running question has one token that is not computed yet. So `shortest_prefill` ranks it ahead of any new question, however short. As long as the running questions fill every place, a new one waits until one of them ends. `take_turns` ranks by how many calls a question has waited, so a new one comes in soon, and a running one gives up its sequence for it and is computed again.

## What to choose

* **`take_turns`** if short questions arrive while long ones run. A new question gets its first text much sooner.
* **`shortest_prefill`** if the work done counts more than the wait. Every time that `take_turns` gives up a sequence, its text is computed again. With many more questions than sequences that's most of the work.

The replies are the same either way.
