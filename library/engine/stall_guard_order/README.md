# Replies near their end first

`stall_guard_order finish_cut age_weight` puts first whoever may write at most `finish_cut` more tokens: replies near their end, but also new questions with a small limit. Then count `age_weight` per call waited, the stored share and the tokens to compute, where all prompts over 4096 are equal. Only a wait of about 1048576 / `age_weight` calls outdoes `finish_cut`. Other replies get no preference for having begun.

[`specs`](specs/Lib.antt) proves for `finish_cut` 16 and `age_weight` 128 on [examples](../goes_first) that this order puts first a short prompt before a long one, one that has waited before one that just came, one with stored text before one without, a reply that has begun before a long new prompt, and a reply near its end before one that is far from it.

A new question whose text is stored, or one that has waited long, can still go before a reply that is being written. [`begun_first`](../begun_first) around the order puts the reply first. [`cut_guessing`](../cut_guessing#a-running-reply-can-stand-still) says where that matters.

**How far waiting carries depends on how the engine counts it.** With `ranked` and `ranking` [the count can start again](../ranked#when-the-count-of-waiting-starts-again) while the question still waits.
