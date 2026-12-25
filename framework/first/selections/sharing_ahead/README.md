# sharing_ahead

**Many people get answers at once, more than would fit if every text had room for its full length, and most texts stay far shorter than that.**

## What it does differently

The default keeps room for a text of full length in every sequence. Here all texts share one memory, so far more can run at once. Otherwise it works much as the default does: it sends the next call while the last one is still being computed, guesses tokens from the text, reads long prompts in pieces and starts a question from another one's text.

A new question comes in only once its text and its whole reply fit, together with all who have begun and all who came before it. [`gives_way`](../../../../library/engine/gives_way) decides that, and whose text is given back.

Questions are read in the order in which they came, with [`first_come`](../../../../library/engine/first_come). The default reads the shortest first. With a tight memory that wastes it: the short ones take places and tokens, are then turned away because older ones come first, and the older long ones get nothing. In order of arrival all replies are done much sooner then. With plenty of memory the first token comes later on average than with the shortest first, but the longest wait for one is much shorter.

It is built for the problem [`sharing`](../../README.md#an-engine-whose-texts-share-memory). The callable has to tell its memory, and to overlap calls itself.

## What to look at

| `measure` prints | Expect |
| --- | --- |
| `wall`, the time for the whole load | shorter if the memory would be full with the default |
| `slowest_gap`, the longest pause within a reply | about the same |

Compare it without the [meter](../../../../callables/meter/README.md), behind which no two calls overlap. Give both engines the same memory and this one a higher `capacity`.

## What it doesn't do

* While the oldest question waits for room, calls don't overlap.
* It counts a common beginning once for every text, though the callable may hold it only once.
* If clients leave `max_tokens` high and then stop early, few run at once.
* With a load that leaves memory free there's nothing to gain. Take the default then.

In [the guard's](../../guard) play no reply stands still for long, also with many questions at once and room for two whole replies. Questions with long prompts may wait long for their first token, as with [`sharing-log`](../../sharing-log).

A real small model has been served on a processor, with memory for one or two texts of full length, and every reply was the same as alone. That was with the shortest question first and not yet with this order, and that callable takes one call at a time. Going ahead on shared memory hasn't been tried with a real model yet, and no times have been taken.
