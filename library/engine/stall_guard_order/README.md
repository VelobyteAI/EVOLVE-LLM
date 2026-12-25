# Replies near their end first

`stall_guard_order` puts first a reply that may write at most `finish_cut` more tokens. After that count waiting, the stored share and how little is left to compute. A question that has waited long enough goes before such a reply too.

The lowest number goes first. [`specs`](specs/Lib.antt) proves on [examples](../goes_first) that this order puts first a short prompt before a long one, one that has waited before one that just came, one with stored text before one without, a reply that has begun before a long new prompt, and a reply near its end before one that is far from it.

A new question whose text is stored, or one that has waited long, can still go before a reply that is being written. So in an engine that doesn't [keep a sequence for its question](../running_ahead#who-keeps-a-sequence), such as [`cut_guessing`](../cut_guessing), put [`begun_first`](../begun_first) around it. On a made-up model replies there stood still for a long time without it, and none did with it. Long prompts were read again and again either way.

**In [`running_ahead`](../running_ahead) the limit on waiting is less dependable than its number says,** because [the count can start again](../ranked#when-the-count-of-waiting-starts-again).
