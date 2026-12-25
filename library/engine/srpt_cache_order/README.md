# The least remaining work first

`srpt_cache_order` puts first the question with the least left to do: the tokens still to compute, and with `out_weight` those it may still write. A reply that has begun gets `decode_bonus` taken off, and every call that a question has waited takes off `age_step`.

The lowest number goes first. [`specs`](specs/Lib.antt) proves on [examples](../goes_first) that this order puts first a short prompt before a long one, one that has waited before one that just came, one with stored text before one without, a reply that has begun before a long new prompt, and a reply near its end before one that is far from it.

A new question whose text is stored, or one that has waited long, can still go before a reply that is being written. So in an engine that doesn't [keep a sequence for its question](../running_ahead#who-keeps-a-sequence), such as [`cut_guessing`](../cut_guessing), put [`begun_first`](../begun_first) around it. On a made-up model replies there stood still for a long time without it, and none did with it. Long prompts were read again and again either way.
