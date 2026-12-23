# overlapped

**Many people get long answers to fresh questions at once, and the card idles between two steps.** The questions are short and the answers share little with them.

## What it does differently

It sends the next call while the last one is still being computed, so the model doesn't wait for the engine. The default sends one call at a time, and guesses tokens from the text instead. This engine guesses nothing. [`overlapped`](../../../../library/engine/overlapped/README.md) says how it works.

The callable has to take names for tokens to come (`later`), and to overlap calls itself. With any other this engine sends one call at a time.

It is built for another problem than the default, [`conversing`](../../README.md#an-engine-for-chat-behind-veils), and has another front.

## What to look at

| `measure` prints | Expect |
| --- | --- |
| `wall`, the time for the whole load | shorter |
| `slowest_gap`, the longest pause within a reply | longer if long prompts come in, since they are computed whole |

Compare it without the [meter](../../../../callables/meter/README.md), behind which no two calls overlap.

## What it doesn't do

* It doesn't cut long prompts. Keep the default for those.
* It gains nothing from text that repeats, as in edits. Keep the default for that too.
* Its front has served a real model, with [`running_ahead`](../running_ahead). We know of no run with this selection.
