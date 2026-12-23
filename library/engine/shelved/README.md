# A shelf of computed texts

`shelved ground plan worth` is a `Keeper` for [`storing`](../storing). It reads the messages that a back sends to its ports, and adds notes that save texts to a store and look for them there. The held plan says which texts to save, the held score which one to give up when the store is full.

## What it can know

It sees messages to ports, nothing else. From a query it knows the text, how much of it is sure, and what a load can save at most ([`reach`](specs/Following.antt)):

* The last `want - 1 - draw` tokens are guesses. They aren't stored, and a rejected guess doesn't count as a text that is leaving.
* The tokens that answers are wanted for are computed again anyway. So it asks for a load only if that saves tokens beyond them. A query with `want` zero can use the whole text.

[`Sure`](specs/Sure.antt) has small examples that are checked with the package.

## Which scores to use

It doesn't see the questions that wait, so a score is always told `wanted` = 0. Three scores say less here than they do in [`ranked`](../ranked):

| Score | With a store |
| --- | --- |
| `most_wanted` | the same as `least_recent`, except that times are told apart less finely |
| `cost_lfu_lru`, `wanted_lfu_lru` | only what they say about length, uses and time |

[`awaited`](../awaited) is the same shelf with a true `wanted`. `stocked` is a back and does see the waiting questions, but it fills the same field with 0.
