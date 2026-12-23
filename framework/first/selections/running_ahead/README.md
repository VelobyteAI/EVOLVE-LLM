# running_ahead

**Many people get long answers at once, some to fresh questions, some with much repeated text, such as edits.** The prompts are short, or begin alike.

## What it does differently

It sends the next call while the last one is still being computed, so the model doesn't wait for the engine. The default sends one call at a time.

A question whose text repeats itself guesses its next tokens from the text, as in the default, and waits for the check of its guess. It does so only while its guesses bring more than one right token on average, and gets another try from time to time. All others go ahead. [`running_ahead`](../../../../library/engine/running_ahead/README.md) says how it works, [`second_chance`](../../../../library/engine/second_chance/README.md) who may guess.

A new question can also start from the text of a reply that is still running.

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
* A question that guesses doesn't go ahead at the same time.
* This front has not served a model yet, and neither has this back.
