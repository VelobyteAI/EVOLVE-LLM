# Notes that know which questions wait

`watching back watcher` adds the notes of a `Watcher` to the messages of a back, as [`storing`](../storing) does with a `Keeper`. A `Watcher` also hears every letter from the front: a question with its text when it arrives, and that a client let go. So it knows which questions wait before the back sends them anywhere.

* It fits around every back that `storing` fits around, and around a back whose calls may name answers to come.
* `kept keeper` makes a `Watcher` of any `Keeper`. It ignores the letters.
* It doesn't hear what the back tells the front.
* Notes only travel with a message that the back sends anyway. A `Watcher` can't send one of its own.

[`awaited`](../awaited) is a `Watcher` that keeps the texts that waiting questions start with.
