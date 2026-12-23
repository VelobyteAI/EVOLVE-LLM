# hosting

A front for [chat with settings](../conversing), proved in parts.

| What | Where |
| --- | --- |
| The play that tells a reply as plain text keeps its rule | `chatting` in [`Chatting`](specs/Chatting.antt) |
| The HTTP veil is clear for any bytes | `http_clear` in [`Wiring`](specs/Wiring.antt) |
| **An engine that keeps `Always_converses` with veils that change nothing also keeps the approved promise, [`Always_direct`](../conversing/specs/Direct.antt)** | `keeps_direct` in [`Keeping`](specs/Keeping.antt) |
| The play behind any clear veils and HTTP is a right front | `hosts` in [`Hosting`](specs/Hosting.antt) |
| Such a front, joined with any back of `Always_backs_within`, gives `Always_converses` | `halves_converse` in the same file |
| If the menu has no settings, the same front works with backs for today's letters: any of [`Plain_backs`](../plain/specs/Backing.antt), and so any of `halves.Always_backs` over a ground that `plain_then` takes | `plain_hosts`, `plain_converse` in the same file |

## The program

[`Teller`](src/telling.rt) is the program of the text play, for any way to count a prompt:

```
pub struct Teller<P> { pub dialect: Dialect, pub book: Book, pub menu: Menu, pub how: P }
```

It implements [`Plays`](../playing#the-program), so `Behind { cover, play }` puts a veil around it and `perform` runs it. `how` is any [`Prompting`](../talk/src/prompting.rt), such as a memory of earlier prompts.

[`Http { name }`](src/carrying.rt) is the program of the HTTP veil, a `Cover`. `wire_keeps` in [`Carrying`](specs/Carrying.antt) says that it does what the veil says. For a reply in a stream it keeps no text, only the start of a character that isn't whole yet.
