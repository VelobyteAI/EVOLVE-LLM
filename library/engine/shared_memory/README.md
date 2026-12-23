# Sequences that share memory

This is a statement and its theorems. It has no program. It widens the [contract](../contract/README.md) to ports whose sequences share one pool of memory, and today's fixed ranges are one case of it.

## What a back may ask

A message is lawful if, after it, the texts of all sequences fit in the pool. Every text a sequence holds counts, the finished ones too, each rounded up to the port's step. Tokens still to be drawn and guesses count as well. A sequence counts once, with its latest text.

**Giving a text back** is an entry with no tokens, whose `keep`, `draw` and `want` are zero. It gets no answer. The port frees that sequence's text before it computes the other entries. Three rules hold:

* Only a port that's told to share ever gets such an entry.
* A text can be given back once its own call has been answered.
* A message has at least one real entry, and at most 65,536 of these beside it. They have a limit of their own, so that a long question can always give back as many texts as it needs. A port that shares makes room for them in what it reads.

Who gives way is a policy. For the oldest question a back can keep free what it can still grow to, its text and all that it may still say (`Reserved`), so that it can always go on.

## What a port promises

`Keeps_room` says it for the proofs:

* it has at least the size it tells;
* it never counts more than the plain sum of the rounded texts, so it may count a common beginning once;
* it has a count wherever the plain sum has one;
* one text of full length fits.

## What a port has to see to itself

The count is taken after a message. A back can't see what happens in between, so this is the port's duty:

* **While a message is carried out.** One entry may start from a text that another entry of the same message replaces. A port that copies needs room for both for a moment. A port that hands its blocks over doesn't.
* **While the call before is still out.** That call may still read blocks that a new message frees. The port keeps them until that call has landed, or the new one waits for it.

A port that needs memory for either takes it off the size it tells. The size told is what the texts may fill, not all the memory there is.

A message that isn't lawful is promised nothing. Its entries fail.

## Engines of today

A back proved for the contract keeps its proof if the port is opened with full ranges: the number of sequences offered, times the rounded full length, is at most the size told (`todays_backs_with_full_ranges`). Fronts don't change (`halves_share`).
