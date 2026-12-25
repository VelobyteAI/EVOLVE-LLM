# A small ground to play on

A back is written for any ground: any number of sequences, any context, any vocabulary. A program that plays a back needs one particular ground, with the proof that a back may be built on it. This package has both, for [`guard_play`](../guard_play).

* **`ground_with seats`** is a ground with one callable, which offers `seats` sequences, takes names for tokens still to come (`later`) and has no store and no draws. It's proved that the ground fits `small_dialect` and has a single callable, for any number of sequences above zero.
* **`ground_storing seats`** is the same ground with one store of 64 places, for a load that shows what a [keeper](../storing) does.
* **`small_dialect`** is a dialect without a tokenizer or a template. No text is ever read or written by it. It's there because a back's promise speaks of a dialect.
* **`Makes`** is what a problem asks of the back it leaves open: on every ground that fits `small_dialect` and has one callable, the back keeps [`Always_backs_within`](../contract). Every back that keeps `Always_backs` does so, too.

Because `Makes` speaks of every such ground and not of one, a single selection can be played with many sequences and with one.
