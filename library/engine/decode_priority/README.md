# Little to compute first

`decode_priority` puts first every question with at most `short_cut` tokens to compute, whatever the others have waited. Replies being written belong to these. Among the rest, few tokens to compute, much stored text and waiting count.

The lowest number goes first. [`specs`](specs/Lib.antt) proves on [examples](../goes_first) that this order puts first a short prompt before a long one, one that has waited before one that just came, one with stored text before one without, and a reply that has begun before a long new prompt.

A new question with as few tokens to compute stands in the same group as a reply. So in an engine that doesn't [keep a sequence for its question](../running_ahead#who-keeps-a-sequence), such as [`cut_guessing`](../cut_guessing), put [`begun_first`](../begun_first) around it. On a made-up model replies there stood still for a long time without it, and none did with it. Long prompts were read again and again either way.
