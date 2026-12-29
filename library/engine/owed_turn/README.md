# A turn for the first in line

`owed_turn asks usual owed` is made of two orders. `usual` answers for `asks` asks, then `owed` until the first new question in line looks different in length, stored tokens or allowed reply, which is taken for gone in. In `ranking` an ask is a call. As `order` of `rests_in_order` there are two at each arrival and answer, and a reply between two calls can pass for the first in line, so `owed` may lose its turn early.

For example, `(owed_turn.owed_turn 16 shortest_prefill.shortest_prefill first_come.first_come)` lets short prompts go first, but a long one that is first in line isn't passed over for ever.

## The price

**Short questions wait noticeably longer for their first token, also on an ordinary day without overload.** So take it if you fear one long wait more than many that are a little longer. It isn't meant as a default.

A smaller number ends long waits sooner and costs the short questions more. With 16 the long waits became much shorter on a made-up model and by reckoning. [`now_and_then`](../now_and_then) costs next to nothing on an ordinary day, but it is a much weaker limit: it can keep missing the moment when a sequence comes free.

## How it knows that the first in line has gone in

An order doesn't see whose question it is. This one looks at the first question that has no token yet: how long it is, how much of it is stored, and how many tokens it may write. If one of the three changes, it takes the question for gone. That can be wrong in two ways:

* **Too early:** its client left, or other questions changed how much of it is stored, as with prompts that begin alike. Then the question may wait for up to `asks` more asks. If that keeps happening, the limit is weaker than its number says.
* **Too late:** the next in line looks just the same. Then `owed` keeps the turn for that one too. With `first_come` nobody is stuck by this: questions go in as they came, and the short ones lose their advantage for so long. With another order as `owed`, check that it lets the first in line go.

## What is proved

* [`Has_the_turn_after`](specs/Lib.antt): if the first in line looks the same in `asks` asks in a row, the next one is answered by `owed`, and so is every one after it for as long as it looks the same.
* `Either_order`: every ask is answered as one of the two orders would have answered it alone.
* If both orders put a reply that is being written before new questions, so does this one. See [`Writers_first`](../writers_first/specs/Lib.antt).

## What it doesn't promise

**That a question is passed at most so many times.** A sequence still has to come free, and that depends on how long the replies are. And [`running_ahead`](../running_ahead#who-keeps-a-sequence) lets a question that goes on from a finished one go before older new ones, whatever the order says.

It was tried on a made-up model, not on a card.
