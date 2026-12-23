# running_ahead

**Many people get answers at once: long answers to fresh questions, edits that repeat much of a text, and now and then somebody sends a long document.**

## What it does differently

It sends the next call while the last one is still being computed, so the model doesn't wait for the engine. The default sends one call at a time.

A question whose text repeats itself guesses its next tokens from the text, as in the default, and waits for the check of its guess. It does so only while its guesses bring more than one right token on average, and gets another try from time to time. All others go ahead, if they are nearly all of those in the last call. Otherwise they wait for the others, so that all go together in one call. [`running_ahead`](../../../../library/engine/running_ahead/README.md) says how it works, [`second_chance`](../../../../library/engine/second_chance/README.md) who may guess, and [`enough_ahead`](../../../../library/engine/enough_ahead/README.md) when the next call starts.

Long prompts go in pieces of the same size as in the default. The next piece is sent while the last one is still being computed.

A new question can also start from the text of a reply that is still running.

The callable has to take names for tokens to come (`later`), and to overlap calls itself. With any other this engine sends one call at a time.

It is built for another problem than the default, [`conversing`](../../README.md#an-engine-for-chat-behind-veils), and has another front.

**Known fault: a reply can stand still for a noticeable time while others go on.** It can happen when more requests are open than the callable has sequences. A reply whose guess is being checked can then lose its sequence to a waiting request, and has to be computed again. The text stays right. This is being mended. Until then, give the callable as many sequences as you expect requests at once, or take the default.

## What to look at

| `measure` prints | Expect |
| --- | --- |
| `wall`, the time for the whole load | shorter |
| `slowest_gap`, the longest pause within a reply | about the same, also when long prompts come in, as long as no more requests are open than there are sequences |

Compare it without the [meter](../../../../callables/meter/README.md), behind which no two calls overlap.

## What it doesn't do

* A question that guesses doesn't go ahead at the same time.
* After a failure it sends a long prompt whole, and the running replies wait for that call.

It has served a real model with the same replies as the default, at `float32`. How much faster it is hasn't been measured with this selection yet.
