# A back that keeps two calls going

`overlapped ground adviser` sends the next call while the last is still out: a reply names the token still to come. If the callable takes no such names, calls go one by one. New questions join, so unlike `async_ahead` it also overlaps while others wait. The oldest goes first, and the `adviser` picks the others. Prompts go whole and hold up replies, and nothing is guessed; `running_ahead` cuts and guesses.

## What it needs

* **A callable that takes names for tokens to come** (`later`), for example [`process`](../../../callables/process/README.md). With any other it sends one call at a time.
* **One trusted port.** No other port may be trusted.
* **An adviser** that [`Advises`](../advising/specs/Lib.antt), such as [`ranking`](../ranking).

Its promise is [`Always_backs_within`](../contract/README.md#naming-an-answer-still-to-come). The problem [`conversing`](../../../framework/first/README.md#an-engine-for-chat-behind-veils) takes it, and [a selection](../../../framework/first/selections/overlapped) is ready. `welcoming` can't take it.

## When to take it

* **Many replies to fresh texts:** take it.
* **Edits, and other replies that repeat much of their prompt:** a back that guesses, such as [`guessing`](../guessing), gets further with each call. `overlapped` makes no guesses.
* **Long prompts:** better [`cut_guessing`](../cut_guessing), which cuts them. `overlapped` sends a prompt whole, and running replies stand still while it is computed. If you take it all the same, give the adviser a budget above the longest prompt. A prompt over the budget waits until it is the oldest question, as [the page of `ranked`](../ranked/README.md#the-budget-and-long-prompts) explains.

A new question can use the stored text of a sequence that is at rest, but not of one that is still running.

## When something goes wrong

* **A call fails for now:** its questions are asked again and keep the tokens they already have. What was sent ahead on the strength of that call is dropped.
* **A question fails for good, or the callable is lost:** the client is told so.
* **A client leaves:** nothing more is sent for its question, and its sequence is free once the calls under way have ended.
* **No sequence is free:** a new question waits until one is. If the oldest question is the one waiting, no new call starts until it can go in. That lasts at most until the calls already under way have ended.

It is proved that every question ends in one of two ways: with its answer, or with word that it failed. The proof relies on the callable to answer its calls and not to put off the same question for ever.

## Beside `async_ahead`

[`async_ahead`](../async_ahead) names tokens to come as well. It goes ahead only while no question waits, and it has no adviser. `overlapped` also goes ahead while questions wait.

## What it has run with

On a trial branch that isn't merged, it served a small model on one card. The replies were right, nearly all calls overlapped, and a step was clearly shorter than with [`batched`](../batched), also with more questions than sequences.
