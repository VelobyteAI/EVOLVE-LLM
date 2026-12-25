# `next_in_line`

**What it doesn't say:** not how long a reply waits after a failed call. It's one step towards that, about a single call before it starts. It doesn't show that the engine ever stands in such a state, and whether the entry then finds room in the message is for [`goes_next`](../goes_next).

**What it is:** a proof, and no part of an engine. If long texts are read in pieces, a rule for pieces decides who may read. So somebody who has to read his whole text again could be passed over. This says when he isn't.

## What's asked of the two rules

* **`Serves_first room feed`:** whoever stands first among those who wait gets something, as long as the call's first entry and those who lack only one token take less than `room`. It doesn't say that he gets his whole text. The engine sees to that: it never cuts a text that has to be read again, so one token is enough for all of it.
* **`Starts_within few first`:** the first piece has at least one token and at most `few`.

[`shared_budget`](../shared_budget) has the first property with its own budget as `room`. A rule that gives everybody the same has it for any `room`. [`fixed_chunk`](../fixed_chunk) has the second.

## What follows

`first_in_line_goes`: a question with a sequence of its own is told to go, and gets a piece, if

* nobody between the call's first entry and him has more than one token to read,
* and `few` and the number of sequences together are less than `room`.

It names no rule. Any two with these properties will do. `first_goes_by_default` puts in a first piece of 256 and a budget of at least 512: it holds for up to 255 sequences.

The number of sequences is enough because no more entries than that are told to go, however many wait.

`Witness` applies it to a small case built by hand: two empty sequences, and somebody behind the oldest question.

## Copies

A few short lemmas are copied from `goes_next`, because it keeps them to itself.
