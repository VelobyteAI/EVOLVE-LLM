# answering_sharing_row

**[`answering_sharing_worth`](../answering_sharing_worth) with open places for who gets a call's tokens.** There `shared_budget` is built in, so prompts get their tokens in the order in which they came. Here [`starts_by_row`](../../../../library/engine/starts_by_row) stands in place of `starts_within`, and a row of [passes](../../../../library/engine/passes) hands them out. The budget and the share of it that counts are still given once.

**As it stands, everything in the row is off,** and each prompt gets exactly what `shared_budget` would give it. That is proved: `with_all_off_it_deals_as_shared_budget`. Exchange one of these to change it:

| After the 1 behind the 100 | What it does | Off |
| --- | --- | --- |
| `first_come` | who gets tokens first: any order | `first_come` |
| 0 | who is left out that many calls in a row goes first | 0 |
| 4294967295 | at most this many tokens a prompt and call | 4294967295 |
| 4294967295 | an even share for each prompt that is read, but never less than this | 4294967295 |
| `fair_pieces 0 1024` | any further pass before the others | a room of 0 |
| `as_it_stands` | how much of a text counts as read | `as_it_stands` |

`rides_apart` stands with 0 here, so replies that are under way go on beside new questions.

## What to know when choosing

* The order here says who gets tokens. Who gets a sequence is said by the one inside `ranking`.
* Keep the budget of `ranking` at its maximum. It counts the whole text of the oldest question, so a small one keeps everybody else out while that prompt is read.
* Who counts as starting still goes by arrival. With another order, a text at rest can be given back for a question that doesn't start yet. That costs time and changes no reply.
* A prompt that gets even one token counts as served. For very long prompts there is the even share.
