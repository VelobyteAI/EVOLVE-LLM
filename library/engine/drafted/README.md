# A drafter on a second port

`drafted ground adviser count piece drafter` works like `guessing`, but its guesses come from `drafter`, a whole back on a port of its own. The first port checks them, so a drafter that is wrong, slow or gone changes no reply.

## When it guesses at all

It takes the first port besides the first one that meets all of these:

* It isn't trusted. A trusted port isn't used for drafting.
* It has at least one sequence.
* It doesn't list the first store of the first port. A drafter with another model must not share that store, and the engine can't tell the models apart, so the stores have to have different names.

If there is none, it serves without guesses and says nothing about it. Look at the ports first if an engine never guesses. [`can_draft`](../can_draft) proves that it has a drafter exactly if one of the first 4,294,967,295 other ports meets these three.

A fourth thing decides how fast it is, not whether it guesses: the port should offer several draws in one call. With none the drafter needs a call for each token.

## What to choose

* **`piece`** is how many tokens it asks the drafter for at a time. A small piece loses less after a wrong guess and leaves the drafter's sequences to other questions. It costs one more question for each piece, and a moment without guesses if the first port is faster.
* It has run with recorded answers as the drafter, not yet with a real small model.
* The drafter's own speed decides what all this brings. What has arrived when the next call starts is the guess; the engine never waits for it.
