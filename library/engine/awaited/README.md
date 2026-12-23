# A store that knows which texts are wanted

`awaited ground plan worth` is [`shelved`](../shelved) with one difference: its score is told how much of each stored text a waiting question starts with. `shelved` sees only messages to ports, so there `wanted` is always 0. Use it with [`watching`](../watching).

## What it changes

It matters when the store is full and a text has to give way. With [`most_wanted`](../most_wanted), a text that a waiting question starts with stays, even if it hasn't been used for a long time. `cost_lfu_lru` and `wanted_lfu_lru` also get back the term that `shelved` leaves out. With a score that ignores `wanted`, such as `least_recent`, use `shelved`: the result is the same, for less work.

[`Forgetting`](specs/Forgetting.antt) has a small example that is checked with the package. A full store holds an older text that a waiting question starts with, and a newer one that nobody wants. `least_recent` gives up the older one, and so does `most_wanted` under `shelved`. Here, `most_wanted` gives up the newer one.

## When a question waits

From its letter until a message feeds its last token, or until its client lets go. If two waiting questions have the same text, one message ends the wait of one of them. The places for texts that leave a sequence are chosen while the questions of the same message still count, so a text isn't overwritten just before it is loaded.

## What it doesn't do

* It knows only the first store of the first port, and nothing of what an earlier run left there.
* It doesn't load anything for a question that still waits.
* When the store is full, each choice compares every stored text with every waiting one.
