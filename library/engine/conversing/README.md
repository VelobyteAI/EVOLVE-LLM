# Chat with settings

A [`Side`](../rules) for chat: what a client of this server is promised. `Always_converses dialect book menu veils ground engine` says that an engine keeps it, for every model and every offer of the ports. If a port has `later`, the model must answer below the vocabulary ([`Answers_within`](../contract/README.md#naming-an-answer-still-to-come)). [`hosting`](../hosting) has a front for it.

## Settings

The callable declares what it understands. A `Menu` lists the settings: the JSON name in quotes, and whether a value has to be a number, a text, one of a fixed list of names, or anything. It also has the most words the settings of one request may take, and a base for seeds.

A request's settings reach the callable as words. For each setting that is given, in the order of the menu:

`its place in the menu (from 0), the number of bytes of its value, the bytes`

The bytes are the JSON value as the client wrote it. Nobody between the client and the callable knows what a setting means. For a menu of `temperature` and `seed`, `"temperature": 0.7, "seed": 42` becomes `0 3 48 46 55 1 2 52 50`. [Examples](specs/Examples.antt) are checked.

* A setting that is missing or `null` has no words. What that means is the callable's to say.
* A value of the wrong form, one that is given twice, and settings that take too many words are refused by name.
* **Names.** `Named` takes only the values in its list, each as it stands in JSON, quotes included. For `model`, any other name gets the 404 of an unknown model. So LoRA adapters are a `model` setting with the names of the adapters and of the base model. `/v1/models` still shows only the book's model.
* **Seeds.** If the menu has `seed` and the request gives none, the server adds one: the base, which the host picks at the start, plus the number of the connection, modulo 2^32. So the reply follows the model under that seed. This says nothing about how random the replies are.
* **Fields the callable doesn't declare** are treated as [`ordinary`](../ordinary) treats them. `top_p`, `top_k`, `min_p` and `seed` can't change a reply at temperature 0 and are ignored there. Once a menu has `temperature` they can, so they are refused by name unless they are declared too.

## What a client gets

* A reply under its settings, with token counts. In a stream they come in the last chunk.
* `/v1/models` and `/health`; status 400 for a request that can't be read, 404 for another path or model, all as `ordinary` words them. A field that isn't supported gets status 400 with its name in the message.
* `context_length_exceeded` with the limit and both sizes, if the prompt and the tokens asked for don't fit. Without `max_tokens`, a reply is only as long as fits.
* Status 429 only if the house was full when the request arrived.
* If the ports fail, status 500, or in a stream what the reply has said so far and then an error. Nothing is shown that this client's own reply didn't hold.

## Veils

A reply is told as plain text first. [Veils](../playing#a-play-around-a-play) may change that text, for example to hide reasoning or to end it early, and the last one writes HTTP. `veils` in the promise are those between the two. Whoever chooses the engine chooses them, so the promise names what was chosen. If they change nothing, an engine also keeps [`Always_direct`](specs/Direct.antt), which has no veils in it: [`keeps_direct`](../hosting/specs/Keeping.antt) proves that.

### What a veil sees

[`Tale`](specs/Tale.antt) says how a reply is told:

`stream, created, 32, tokens of the prompt, 252, text, 255, how it ended, tokens of the reply, 32`

* `stream` is the byte 1 or 0. The three numbers are decimal. The HTTP veil reads `created` modulo 2^64 and the numbers of tokens modulo 2^32, which is what a program can hold.
* How it ended is the byte 1 if it stopped by itself, 0 if it ran out of tokens, and 2 if the ports failed.
* Before the first token nothing is told. If the ports fail then, only the end is.
* The text comes whole, whether or not the client wants a stream. Nothing has been cut at a stop text.
* An answer without a reply is 254 and then the finished HTTP. A veil has to leave it alone.

A veil that wants to end a reply sees it in `stops` as it would end if the ports failed now, with the right number of tokens. So it cuts the text and writes 1 in place of 2.

The HTTP veil is right for any bytes, whatever the veils before it do. It drops what can't be part of a character, holds back a character until it is whole, and takes what it can't read for a failure.

### What a client asks of the veils

[`wish_of menu book raw`](specs/Asking.antt) reads it from a whole request, and `wish_of` in the program returns it:

* `stops`: `stop` is `null`, a text or a list of up to 32 texts, each of 1 to 64 bytes. An empty text alone counts as none.
* `reasoning`: `include_reasoning`, true if it is missing or `null`.

The reader refuses by name whatever isn't one of these, and does nothing else with them. So **a promise whose veils don't cut at `stops` says that `stop` has no effect**, and the same goes for `include_reasoning`. `chat_template_kwargs` may only be `null`, `{}` or `{"enable_thinking": false}`.

## The reader

```
pub fn heard<P: Prompting>(dialect: &Dialect, book: &Book, menu: &Menu, how: &mut P, id: u64, raw: &[u8]) -> Meant
```

It reads what a client has sent so far, and `Means` says that it does so exactly as the promise does. `Waits` carries the number of bytes before which asking again is useless. `Wants` has the settings as words, the prompt as tokens, the budget and whether the client wants a stream.

`how` turns the messages into tokens. Any [`Prompting`](../talk/src/prompting.rt) will do, so a memory of earlier prompts can be put there.
