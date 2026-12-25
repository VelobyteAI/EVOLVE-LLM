# Replies and new prompts take turns

`phase_rank_order` prefers replies and short prompts for `decode_waves` calls, and then new prompts for one call, if one longer than `short_cut` waits. The preference is `phase_bonus`. The remaining work, stored text and waiting count beside it.

The lowest number goes first. [`specs`](specs/Lib.antt) proves on [examples](../goes_first) that this order puts first a short prompt before a long one, one that has waited before one that just came, one with stored text before one without, a reply that has begun before a long new prompt, and a reply near its end before one that is far from it. These examples speak of the first call, in which replies are preferred.

In the call for new prompts a reply that is being written can be left out. So in an engine that doesn't [keep a sequence for its question](../running_ahead#who-keeps-a-sequence), such as [`cut_guessing`](../cut_guessing), put [`begun_first`](../begun_first) around it. On a made-up model replies there stood still for a long time without it, and none did with it. Long prompts were read again and again either way.

Inside [`begun_first`](../begun_first) replies always go first, and the turns only concern new prompts.
