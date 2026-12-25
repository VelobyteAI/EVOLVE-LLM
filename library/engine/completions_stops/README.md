# `completions_stops`

Takes 2 to 32 stop texts on `/v1/completions`. The reply ends at the one that is complete first, and of two that end together at the one listed first, as in chat.

**How:** the reader below hears the same request without `stop`, and [`sure_stops`](../sure_stops) ends the reply. A request with one stop text or none stays as it is.

* **In a completion the thoughts are plain text,** so a stop text counts in them too.
* **A value that chat refuses** is refused here as well: an empty text in the list, one that is too long, or something that isn't a text.

| Name | What it is |
| --- | --- |
| `stops_apart` | The reader. It stands round the choice by path |
| `several_asked`, `stops_there` | Whether a request has several, and which. For [`by_wish`](../by_wish) and `sure_stops` |
| `apart_asked` | The entry in the [list of kinds](../kinds) |
| `apart_bodies` | What [`json_kind`](../json_kind) needs, as the request is written anew |

**The cover comes separately.** The reader only takes the stop texts away. Without `sure_stops` over the reply nothing would stop at them. The entry demands it, so such an engine isn't accepted.
