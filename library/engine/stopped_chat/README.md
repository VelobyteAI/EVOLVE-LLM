# stopped_chat

For a request with one stop text or none, a play behind [`sure_stops`](../sure_stops) does what today's chat does. The play is given the request with an empty stop, and the stop text goes to the veil.

| What | Where |
| --- | --- |
| Behind `sure_stops` and HTTP, the rule of the play equals today's `sends`, also when the ports fail | `stops_as_chat` in [`Ruling`](specs/Ruling.antt) |
| The same around everything the play owes. The question whether there is room carries the request with the empty stop | `owed_as_chat`, there |
| The veil [`reasoning`](../reasoning) in between changes nothing, because this play marks no reasoning | `reasoning_is_nothing` in [`Reasoning`](specs/Reasoning.antt) |

The equality assumes three things: a well-formed dialect, a stop text in UTF-8, and a prompt and budget that together stay below 2^32. A worker checks the dialect when it opens it, and doesn't start without one that is well formed. An empty stop and a short prompt meet the other two.

Not proved here: that a whole engine built this way keeps `Always_direct`.
