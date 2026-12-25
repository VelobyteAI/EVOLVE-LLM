# `asked_anew`

Serves a request by asking for another one in its place. A `Change` says for a request which fields the other one has, or that it should stay as it is. The reader below then hears the other one, and the client gets its reply.

**Two changes so far:** [`thinking_switch`](../thinking_switch) takes the switch out, and [`parts_joined`](../parts_joined) writes several text parts as one.

* **The new request always goes to `/v1/chat/completions`,** whatever the path was. So a `Change` has to leave completions alone. [`completions_stops`](../completions_stops) and [`completions_ids`](../completions_ids) ask anew on their own path.
* **It isn't changed twice.** The reader below hears it, not this one.
* **A request that hasn't come whole** waits as before. If the new one can't be read, the client gets an error 400.

**The entry `anew_asked`** says what's promised: the reply is what the list below allows for the other request. `veils_anew` and `cover_anew` treat the reply by the other request too, and `anew_bodies` tells [`json_kind`](../json_kind) where the body now begins.
