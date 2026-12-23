# stop_texts

**For chat, take [`sure_stops`](../sure_stops) instead.** If the ports fail in the middle of a streamed reply, `stop_texts` also tells the text it was holding back because a stop text might have begun. With the stop text `END`, a reply that breaks off after `abEN` tells `abEN`, though the whole reply might have been `ab`. The [promise of chat](../talk/specs/Profile.antt) (`Interrupted`) allows only a beginning of the whole reply.

| | Holds back | When the ports fail | Today's promise |
| --- | --- | --- | --- |
| `stop_texts` | only what may be the beginning of a stop text | tells what it held | not kept |
| `sure_stops` | always as much as chat does today: one byte less than the longest stop text, and no part of a character | tells nothing more | kept for one stop text: [`stops_as_chat`](../stopped_chat/specs/Ruling.antt) proves that the rule of a play behind it equals today's |

So `stop_texts` is for a client that wants the text sooner and doesn't need that promise.

Both end a reply at the first of several texts, and take the texts from the same setting, `Wished`. They search the answer only, not reasoning or the arguments of a call, where [`channels`](../channels) marks them.

[`single_stop`](../single_stop) compares `stop_texts` with chat's own search for one stop text: both cut at the same place.
