# A turn for the first in line

`owed_turn asks usual owed` is made of two orders. `usual` gives `asks` answers, then `owed` all of them until the first new question in line looks different in length, stored tokens or allowed reply, which is taken for gone in. A smaller `asks` ends long waits sooner. If its stored tokens change while it waits, `owed` loses its turn early; if the next in line looks the same, it keeps it for that one too.

For example, with `(owed_turn.owed_turn 16 shortest_prefill.shortest_prefill first_come.first_come)` short prompts go first. But once the same new question has been first in line for 16 answers, the questions go as they came until it has gone in.

## How it knows that the first in line has gone in

An order doesn't see whose question it is. This one looks at the first question that has no token yet, and only at its three numbers. That can be wrong in two ways:

* **Too early:** other questions changed how much of it is stored, as with prompts that begin alike. Then the question may wait for up to `asks` more answers. If that keeps happening, the limit is weaker than its number says.
* **Too late:** the next in line looks just the same. Then `owed` keeps the turn for that one too.

**Take an `owed` that lets the first in line go,** such as `first_come`. Another one keeps the turn for as long as that question stays there.

**It fits [`rests_in_order`](../rests_in_order#its-places) badly.** It knows a new question by `given`, and there that is 0 for replies too. So a reply that stands first in the list is taken for the first in line, and as its length changes with every answer, `owed` loses its turn or doesn't get it.

## What is proved

* [`Has_the_turn_after`](specs/Lib.antt): if the first in line looks the same in `asks` asks in a row, the next one is answered by `owed`, and so is every one after it for as long as it looks the same.
* `Either_order`: every ask is answered as one of the two orders would have answered it alone.
* If both orders put a reply that is being written before new questions, so does this one. See [`Writers_first`](../writers_first/specs/Lib.antt).

## What it doesn't promise

**That a question is passed at most so many times.** `owed` only gives an order. Where whoever has a place keeps it, as in [`running_ahead`](../running_ahead#who-keeps-a-sequence), one still has to come free, and that depends on how long the replies are.
