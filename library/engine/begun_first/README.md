# Replies that have begun go first

`begun_first order` puts replies that have written at least one token before new questions and leaves the new ones to `order`. A prompt read in pieces doesn't count as begun. It is for `ranking` in engines that don't keep a sequence for its question, where a new one could otherwise take a reply's. As `order` of `rests_in_order` it changes nothing, since replies keep their places there anyway.

## Why

A reply that is being written has one token to compute. A new question can have just one as well, when its text is already stored, for instance because the same question was asked before. `shortest_prefill` then gives both the same score, and [`ranked`](../ranked) takes the one that stands first in the list. If that is the new question, it can get the reply's sequence. The reply has to be computed again, and if the same question keeps coming, it stands still.

`response_ratio` and `take_turns` let that happen too. [`writers_first_case`](../writers_first_case) shows it for all three with a computed example.

## The order

The lowest score goes first:

1. **A reply that is being written**, with at most one token to compute, gets 0.
2. **A reply that has begun but lost its stored text** gets 1. So it doesn't push out a reply that still has its text.
3. **A new question** gets the score of `order` plus 2, so new questions keep their order among themselves.

`(begun_first.begun_first shortest_prefill.shortest_prefill)` goes wherever an order goes, for example into `ranking`.

It is proved that a reply being written always scores lower than any new question, whatever `order` says. The statement is [`Writers_first`](../writers_first/specs/Lib.antt). An order of your own that rates each question by itself gets it from `by_rate`, with one sentence about its rate.

## What it doesn't do

* **It doesn't move the oldest question.** An engine like `cut_guessing` always takes the oldest question first, whatever the order says. If replies hold every sequence and the oldest question is a new one, a reply still loses its sequence. [`running_ahead`](../running_ahead#who-keeps-a-sequence) settles who keeps a sequence before it asks the order.
* **New questions wait longer.** While replies fill every place, a new question gets in only as the oldest, or when a reply ends.
