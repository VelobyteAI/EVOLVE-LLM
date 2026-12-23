# stop_texts

**For chat, take [`sure_stops`](../sure_stops) instead.** If the ports fail in the middle of a streamed reply, `stop_texts` also tells the text it was holding back because a stop text might have begun. With the stop text `END`, a reply that breaks off after `abEN` tells `abEN`, though the whole reply might have been `ab`. The [promise of chat](../talk/specs/Profile.antt) (`Interrupted`) allows only a beginning of the whole reply. `sure_stops` tells `ab` and is the same in everything else, but for one case that follows from it: with several stop texts, one that is complete inside the held text doesn't end a reply that broke off.

A veil that ends a reply at the first of several texts. It searches the answer only, not reasoning or the arguments of a call, where [`channels`](../channels) marks them, and holds back what may be the beginning of a stop text.

[`single_stop`](../single_stop) compares it with chat's own search for one stop text: both cut at the same place.
