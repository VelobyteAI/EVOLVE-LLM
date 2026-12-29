# Replies that have begun go first

`begun_first order` puts replies that have written at least one token before new questions, those with their text still stored before those that lost it, and leaves the new ones to `order`. A prompt read in pieces doesn't count as begun. It helps around an order that can let a new question pass a reply, such as `shortest_prefill`; around one that puts replies first anyway it changes nothing.

## Why

`shortest_prefill`, `response_ratio` and `take_turns` can give a new question the same number as a reply that is being written, or a lower one: the first two if its text is already stored, the third if it has waited longer. [`writers_first_case`](../writers_first_case) shows it for all three with a computed example. What a reply can lose by that is said with [`ranked`](../ranked#what-a-running-question-looks-like-to-a-score) and [`cut_guessing`](../cut_guessing#a-running-reply-can-stand-still).

## The order

The lowest score goes first:

1. **A reply that is being written**, with at most one token to compute, gets 0.
2. **A reply that has begun but lost its stored text** gets 1.
3. **A new question** gets the score of `order` plus 2, so new questions keep their order among themselves.

`(begun_first.begun_first shortest_prefill.shortest_prefill)` goes wherever an order goes, for example into `ranking`. It knows a reply by `given`. In [`rests_in_order`](../rests_in_order#its-places) that is always 0, so there it changes nothing.

It is proved that a reply being written always scores lower than any new question, whatever `order` says. The statement is [`Writers_first`](../writers_first/specs/Lib.antt). An order of your own that rates each question by itself gets it from `by_rate`, with one sentence about its rate.
