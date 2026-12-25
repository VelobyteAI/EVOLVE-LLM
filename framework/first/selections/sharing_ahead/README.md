# sharing_ahead

**Many people get answers at once, more than would fit if every text had room for its full length, and most texts stay far shorter than that.**

## What it does differently

The default keeps room for a text of full length in every sequence. Here all texts share one memory, so far more can run at once. Otherwise it works as the default does: it sends the next call while the last one is still being computed, guesses tokens from the text, reads long prompts in pieces and starts a question from another one's text.

A new question comes in only once its text and its whole reply fit, together with all who have begun and all who came before it. [`gives_way`](../../../../library/engine/gives_way) decides that, and whose text is given back.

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

It hasn't served a real model yet.
