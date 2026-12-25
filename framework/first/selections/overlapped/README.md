# overlapped

**Many people get long answers to fresh questions at once, and the card idles between two steps.** The questions are short and the answers share little with them.

## What it does differently

It sends the next call while the last one is still being computed, so the model doesn't wait for the engine. So does the default, which also guesses tokens from the text and cuts long prompts. This engine guesses nothing. Among the replies that have begun and new questions, those that have begun go first ([`begun_first`](../../../../library/engine/begun_first)): this engine keeps no sequence for a question, and without that order a reply could stand still for a long time while others asked the same. [`overlapped`](../../../../library/engine/overlapped/README.md) says how it works.

The callable has to take names for tokens to come (`later`), and to overlap calls itself. With any other this engine sends one call at a time.

It is built for the same problem as the default, [`conversing`](../../README.md#an-engine-for-chat-behind-veils).

## What to look at

| `measure` prints | Expect |
| --- | --- |
| `wall`, the time for the whole load | shorter |
| `slowest_gap`, the longest pause within a reply | longer if long prompts come in, since they are computed whole |

Compare it without the [meter](../../../../callables/meter/README.md), behind which no two calls overlap.

## What it doesn't do

* It doesn't cut long prompts. Keep the default for those.
* It gains nothing from text that repeats, as in edits. Keep the default for that too.

It has served a real model, though not yet with the replies that have begun in front.
