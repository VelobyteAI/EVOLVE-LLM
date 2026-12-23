# hosting

A front for [chat with settings](../conversing), proved in parts.

| What | Where |
| --- | --- |
| The play that tells a reply as plain text keeps its rule | `chatting` in [`Chatting`](specs/Chatting.antt) |
| The HTTP veil is clear for any bytes | `http_clear` in [`Wiring`](specs/Wiring.antt) |
| **An engine that keeps `Always_converses` with [today's reader](../conversing/README.md#the-reader) and no veil but HTTP also keeps the approved promise, [`Always_direct`](../conversing/specs/Direct.antt)** | `keeps_direct` in [`Keeping`](specs/Keeping.antt) |
| The play over any reader that `Reads`, behind any clear veils, is a right front | `hosts` in [`Hosting`](specs/Hosting.antt) |
| Such a front, joined with any back of `Always_backs_within`, gives `Always_converses` | `halves_converse` in the same file |
| If the reader gives neither settings nor notes, the same front works with backs for today's letters: any of [`Plain_backs`](../plain/specs/Backing.antt), and so any of `halves.Always_backs` over a ground that `plain_then` takes | `plain_hosts`, `plain_converse` in the same file |

## The program

```
pub fn hosting_open<level l, R: Reader<l> + Drop<l>, C: Cover<l> + Drop<l>>(dialect: Dialect, reader: R, cover: C) -> impl Component<l, Port> + Drop<l>
```

* `reader` says what a request means. A front for tools, for another template or with a memory of prompts is this one with another [`Reader`](../conversing/README.md#the-reader).
* `cover` is the program of all veils, from the innermost to the one that writes HTTP. Put them together with [`playing.stacked`](../playing).

[`Teller`](src/telling.rt) is the program of the text play. It implements [`Plays`](../playing#the-program). It keeps a dialect of its own beside the reader's, so the tables of the tokenizer are in memory twice.

[`http_open(name)`](src/carrying.rt) is the program of the HTTP veil. `wire_keeps` in [`Carrying`](specs/Carrying.antt) says that it does what the veil says. For a reply in a stream it keeps no text, only the start of a character that isn't whole yet. [`fields`](../fields) can stand in its place.
