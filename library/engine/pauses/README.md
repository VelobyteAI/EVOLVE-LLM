# `pauses`

**What it is:** the statement how long a reply that has begun can go without a new token.

**In a sentence:** from its first word on, a running reply gets a token from at least every second call, as long as its own call doesn't fail and calls come back in order. That is for the default's limits. With longer texts or more sequences the number is greater, see [the number](#the-number).

[`running_ahead`](../running_ahead) keeps it, and that is proved: `never_silent_for_long`.

## What it doesn't say

* **Nothing about time.** It counts calls. One call is one step of the model for everybody in it, and with long prompts a step takes longer than with single tokens. If the server stands still as a whole, no call comes back, and then there is nothing to count. That the engine itself goes on sending calls is another statement, [`Always_backs_within`](../contract).
* **Nothing after a reply's own failure.** If its own entry fails, it has to be asked again, and the count only starts anew with its next token. In between there is no promise yet.
* **Nothing for a question that hasn't begun.** How long it waits for its first token depends on how many are before it.

## Where the order comes from

The count rests on calls coming back in the order in which they were sent. No proof says so today. It is trust in the callable:

* The worker's own process callable keeps one queue and hands back from its front, whether a call worked or failed. That is so by its code and its tests.
* [The page for callables](../../../framework/vendor/CALLABLE.md) allows any order. With a callable that uses this, the number doesn't hold.

It is meant to become an offer: the callable says at the start that it hands back in order, as it says today that it takes names for tokens to come, and the worker checks it. An engine on a callable that doesn't say so then simply has no such number.

## What counts

* **A call counts when it lands,** whether it worked or failed. A call that was already out when the reply got its last token counts, too.
* **Failures of others don't stop the count.** Only a failure of the reply's own entry does.
* **An engine names the entry of each reply beforehand.** `Names_well` demands that the named entry really is the reply's: it has the reply's text up to there, followed by the guess that it carries, its settings, and it wants the right number of answers. So an engine can't excuse itself with somebody else's failure.
* **If the named entry rests on one that has already failed,** no text can be right for it, and the demand on its text is empty. The demands on settings and answers stay.
* **Two questions with the very same text and settings can't be told apart** by this. For them an engine might name the twin's entry.
* **Every event of a silent stretch must be one that may happen** in the given world. That follows anyway if the whole run is lawful: `each_step_may_come`.

## The number

`by_call` is 2 plus the number of calls that can leave a reply out because they are full.

* **The two:** the call that is already out when the reply is told a token, and its own.
* **`left_out`, the calls that are full without it:** `fit` entries always fit into one call, however long they are, because `fit` is the most words of a call divided by the longest entry that the limits allow. In a full call all of them stood before the reply. Afterwards they have had their turn and stand behind it, all but the oldest. So with `n` sequences it is `(n - 1) / (fit - 1)`, rounded down.

It takes every entry at its longest, also those of replies that failed and have to be read anew. A reply that is being written normally sends one token, so the greater numbers say what can't be exceeded, not what happens.

| Context | Words of settings | Sequences | A token from at least every |
| --- | --- | --- | --- |
| 4096 | 1000 | 16 | second call |
| 4096 | 61,680 | 16 | third call |
| 131,072 | 1000 | 256 | 44th call |

`Examples` computes them. The longest entry has to fit twice into a call: `Fits_twice`.

## Is anybody ever quiet?

Yes. Two runs in [`tried_ahead`](../tried_ahead/specs/Silence.antt) are computed: in one a reply gets nothing from one call and a token from the next, and in the other somebody else's entry fails in just that call.
