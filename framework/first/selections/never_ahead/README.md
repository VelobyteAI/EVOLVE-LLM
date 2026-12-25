# never_ahead

**A large model answers many people at once: each call takes tens of milliseconds, and the answers repeat parts of what stands before them, as edits do.**

## What it does differently

The default sends the next call while the last one is still being computed, if nearly nobody in it waits for the check of a guess. With a large model that saves little, since the pause between calls is short beside the call itself. And a question that goes ahead can't guess, so it loses more than the pause is worth.

Here a call goes out only when the last one has come back. So every question is in every call, and each may guess every time. [`wait_ratio_ahead`](../../../../library/engine/wait_ratio_ahead/package.evolve) with 100, 0 and 64 says so: the next call goes ahead only if at least 64 questions could go with it.

It also guesses otherwise. The default looks for a stretch of tokens that stood in the text before, and guesses only if it is long. [`lz_suffix`](../../../../library/engine/lz_suffix/package.evolve) guesses from a single token on, and more tokens the longer the stretch is, up to 16. In a full call [`evenly_cut`](../../../../library/engine/evenly_cut/package.evolve) shortens the guesses, evenly for all.

A call may read four times as many tokens of new prompts as in the default.

It is built for the same problem as the default, [`conversing`](../../README.md#an-engine-for-chat-behind-veils).

## What to look at

| `measure` prints | Expect |
| --- | --- |
| `wall`, the time for the whole load | shorter with a large model, longer with a small one |
| `slowest_gap`, the longest pause within a reply | longer when long prompts come in, since more of them goes into a call |

It has been measured with Qwen3-8B only, on one card, against the same engine that does go ahead. It was ahead where answers repeat what stands before them and in chats. Where many long answers to long prompts are written at once, the two were level. Where your model lies, only your own load can say.

## What it doesn't do

* It isn't for small models. There the pause between calls counts.
* With 64 or more sequences it can go ahead after all. Raising the last 64 isn't possible, so take fewer sequences.
* It doesn't use a trained guesser. For a large model that has one, that would be worth more than anything here.
