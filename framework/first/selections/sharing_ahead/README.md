# sharing_ahead

**Many people get answers at once, more than would fit if every text had room for its full length, and most texts stay far shorter than that.**

## What it does differently

The default keeps room for a text of full length in every sequence. Here all texts share one memory, so far more can run at once. Otherwise it works much as the default does: it sends the next call while the last one is still being computed, guesses tokens from the text, reads long prompts in pieces and starts a question from another one's text.

A new question comes in only once its text and its whole reply fit, together with all who have begun and all who came before it. [`gives_way`](../../../../library/engine/gives_way) decides that, and whose text is given back.

Questions are read in the order in which they came, with [`first_come`](../../../../library/engine/first_come). The default reads the shortest first. Many questions are open at once here, so the longest wait and the end of the whole load count most: in order of arrival the longest wait for a first token is much shorter, and the last reply is done a little sooner. The price is that the first token comes later on average where a few long prompts stand among many short ones. If that average matters more to you, write `shortest_prefill.shortest_prefill` for `first_come.first_come` in the log.

The order counts when memory is plentiful. With little memory it hardly does, and that is meant so: `gives_way` then decides by arrival who comes in. The aim is that whoever has begun needn't stop. The pieces of that rule are proved, but not yet that the whole engine keeps to it; [the guard](../../guard) has played it. If it ever fails, a reply loses its stored text, which is then computed again. The answer stays right, and the memory never gets too full.

It is built for the problem [`sharing`](../../README.md#an-engine-whose-texts-share-memory). The callable has to tell its memory, and to overlap calls itself.

## What to look at

| `measure` prints | Expect |
| --- | --- |
| `wall`, the time for the whole load | shorter if the memory would be full with the default |
| `slowest_gap`, the longest pause within a reply | about the same |

Compare it without the [meter](../../../../callables/meter/README.md), behind which no two calls overlap. Give both engines the same memory and this one a higher `capacity`.

## What it doesn't do

* Nothing promises how long a reply may stand still.
* While the oldest question waits for room, calls don't overlap.
* Leave the `100` in the log as it is: only with that is it proved that the replies let in fit together at full length. With `50` the guard stops the engine: more long prompts come in than fit at full length, and then a running reply stands still for a long time.
* It counts a common beginning once for every text, though the callable may hold it only once.
* If clients leave `max_tokens` high and then stop early, few run at once.
* With a load that leaves memory free there's nothing to gain. Take the default then.

In [the guard's](../../guard) play no reply stands still for long, also with many questions at once and room for two whole replies. Questions with long prompts may wait long for their first token, as with [`sharing-log`](../../sharing-log).

It has served a small real model on a card, in `float32`, with the memory nearly full, and every reply was the same as alone. In the plays where it was counted, only texts of finished replies were given back. That a running reply comes back rightly after losing its text is shown by the proof and by the guard's games, but not yet on a card with this engine. No gain has been shown yet.
