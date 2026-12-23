# hosting

A front for [chat with settings](../conversing), proved in parts.

| What | Where |
| --- | --- |
| The play that tells a reply as plain text keeps its rule | `chatting` in [`Chatting`](specs/Chatting.antt) |
| The HTTP veil is clear for any bytes | `http_clear` in [`Wiring`](specs/Wiring.antt) |
| Behind the HTTP veil alone, the rule is the one without veils | `unveiled` in [`Unveiled`](specs/Unveiled.antt) |
| The play behind any clear veils and HTTP is a right front | `hosts` in [`Hosting`](specs/Hosting.antt) |
| Such a front, joined with any back of `Always_backs_within`, gives `Always_converses` | `halves_converse` in the same file |
