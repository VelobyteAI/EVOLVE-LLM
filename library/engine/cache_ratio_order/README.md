# A large stored share or a long wait first

`cache_ratio_order` counts only the share of the text that is stored and the calls that a question has waited. It doesn't look at how long the prompt is: of two without stored text that came together, neither is preferred.

The lowest number goes first. [`specs`](specs/Lib.antt) proves on [examples](../goes_first) that this order puts first one that has waited before one that just came, and one with stored text before one without.

A new question whose text is stored, or one that has waited long, can still go before a reply that is being written. So in an engine that doesn't [keep a sequence for its question](../running_ahead#who-keeps-a-sequence), such as [`cut_guessing`](../cut_guessing), put [`begun_first`](../begun_first) around it. On a made-up model replies there stood still for a long time without it, and none did with it. Long prompts were read again and again either way.
