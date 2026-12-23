# Chat with settings

A [`Side`](../rules) for chat: what a client of this server is promised. `Always_converses dialect book menu ground engine` says that an engine keeps it, for every model and every offer of the ports. If a port has `later`, the model must answer below the vocabulary ([`Answers_within`](../contract/README.md#naming-an-answer-still-to-come)). No front meets it yet.

## Settings

The callable declares what it understands. A `Menu` lists the settings: the JSON name in quotes, and whether a value has to be a number, a text or anything. It also has the most words the settings of one request may take, and a base for seeds.

A request's settings reach the callable as words. For each setting that is given, in the order of the menu:

`its place in the menu (from 0), the number of bytes of its value, the bytes`

The bytes are the JSON value as the client wrote it. Nobody between the client and the callable knows what a setting means. For a menu of `temperature` and `seed`, `"temperature": 0.7, "seed": 42` becomes `0 3 48 46 55 1 2 52 50`. [Examples](specs/Examples.antt) are checked.

* A setting that is missing or `null` has no words. What that means is the callable's to say.
* A value of the wrong form, one that is given twice, and settings that take too many words are refused by name.
* **Seeds.** If the menu has `seed` and the request gives none, the server adds one: the base, which the host picks at the start, plus the number of the connection, modulo 2^32. So the reply follows the model under that seed. This says nothing about how random the replies are.
* **Fields the callable doesn't declare** are treated as [`ordinary`](../ordinary) treats them. `top_p`, `top_k`, `min_p` and `seed` can't change a reply at temperature 0 and are ignored there. Once a menu has `temperature` they can, so they are refused by name unless they are declared too.

## What a client gets

* A reply under its settings, with token counts. In a stream they come in the last chunk.
* `/v1/models` and `/health`; status 400 for a request that can't be read or a field that isn't supported, 404 for another path or model, all as `ordinary` words them.
* `context_length_exceeded` with the limit and both sizes, if the prompt and the tokens asked for don't fit. Without `max_tokens`, a reply is only as long as fits.
* Status 429 only if the house was full when the request arrived.
* If the ports fail, status 500, or in a stream what the reply has said so far and then an error. Nothing is shown that this client's own reply didn't hold.
