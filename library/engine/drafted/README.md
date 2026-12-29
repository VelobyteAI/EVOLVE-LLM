# A drafter on a second port

`drafted ground adviser count piece drafter` is `guessing` with guesses from `drafter`, a whole back on another port. The first port checks them, so a bad or lost drafter changes no reply. `piece` is how many tokens it is asked for at a time: a lower one loses fewer after a wrong guess, but asks more. It never guesses unless another port is untrusted, has a sequence and doesn't list the first port's first store.

`drafting_ground ground` is `ground` with only one port besides the first: the one that `drafted` picks to guess, or none if no port can. It decides nothing. Give it to the back that `drafted` takes as `drafter`; anywhere else it only hides the other ports.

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
