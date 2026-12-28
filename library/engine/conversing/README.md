# Chat with settings

A [`Side`](../rules) for chat: what a client of this server is promised. `Always_converses dialect reader veils ground engine` says that an engine keeps it, for every model and every offer of the ports. If a port has `later`, the model must answer below the vocabulary ([`Answers_within`](../contract/README.md#naming-an-answer-still-to-come)). [`hosting`](../hosting) has a front for it, and [`contract/promises/conversing`](../../../framework/first/README.md#an-engine-for-chat-behind-veils) asks for an engine.

## Settings

The callable declares what it understands. A `Menu` lists the settings: the JSON name in quotes, and whether a value has to be a number, a text, one of a fixed list of names, or anything. Each setting also has a `state`, which says what it does to computed text: `Same` changes nothing, `Compared` changes it and the callable compares, and `Apart` means that texts under different values must never be continued from one another. [`Mingles menu`](specs/Wishes.antt) says that no setting is `Apart`. Nothing in this promise depends on it. It also has the most words the settings of one request may take, and a base for seeds.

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
  **Known:** some requests get the right status with the wrong reason. If the JSON is fine but the chat in it isn't, as with an empty list of `messages`, `messages` twice, both token limits at once, `"stop": [""]` or half a surrogate pair, the error still speaks of `Content-Length` and JSON. `ordered` in [`hearing.rt`](src/hearing.rt) knows only one answer for all that can't be read. A better one changes its statement, on which the readers of other packages rest.
* `context_length_exceeded` with the limit and both sizes, if the prompt and the tokens asked for don't fit. Without `max_tokens`, a reply is only as long as fits.
* Status 429 only if the house was full when the request arrived.
* If the ports fail, status 500, or in a stream what the reply has said so far and then an error. Nothing is shown that this client's own reply didn't hold.

## Veils

A reply is told as plain text first. [Veils](../playing#a-play-around-a-play) may change that text, for example to hide reasoning or to end it early, and the last one writes HTTP. `veils` in the promise are all of them, stacked. Whoever chooses the engine chooses them, so the promise names what was chosen. If the reader is today's and HTTP the only veil, an engine also keeps [`Always_direct`](specs/Direct.antt), which has no veils in it: [`keeps_direct`](../hosting/specs/Keeping.antt) proves that.

### What a veil sees

[`Tale`](specs/Tale.antt) says how a reply is told:

`stream, created, 32, tokens of the prompt, 252, text, 255, how it ended, tokens of the reply, 32`

* `stream` is the byte 1 or 0. The three numbers are decimal. The HTTP veil reads `created` modulo 2^64 and the numbers of tokens modulo 2^32, which is what a program can hold.
* How it ended is the byte 1 if it stopped by itself, 0 if it ran out of tokens, and 2 if the ports failed.
* Before the first token nothing is told. If the ports fail then, only the end is.
* The text comes as far as no stop text can take it back, whether or not the client wants a stream.
* An answer without a reply is 254 and then the finished HTTP. A veil has to leave it alone.

A veil that wants to end a reply sees it in `stops` as it would end if the ports failed now, with the right number of tokens. So it cuts the text and writes 1 in place of 2.

The HTTP veil is right for any bytes, whatever the veils before it do. It drops what can't be part of a character, holds back a character until it is whole, and takes what it can't read for a failure.

## The reader

What a request means is an argument of the promise, too. A [`Reader`](specs/Readers.antt) has two functions of the client's number and what it has sent so far:

* `hear` says whether to wait, to answer at once or to ask the model, and with which settings, prompt, budget and stop text. The promise is about this.
* `notes` gives words for the back, such as hints on what to keep. The front passes them on, and **the promise says nothing about them**.

[`Reads dialect longest reader`](specs/Readers.antt) is all that a front needs of one:

* While nothing has been sent, it waits.
* Whether a request is complete doesn't depend on the client's number.
* What it asks the model fits the context and the vocabulary, and the settings are at most `longest` words.
* The notes are at most `longest` words.

A program for a reader implements the trait [`Reader`](src/reading.rt):

```
fn read(&mut self, id: u64, raw: &[u8]) -> Meant
```

`Means` says that it does what the reader says. `Waits` carries the number of bytes before which asking again is useless.

Today's reader is `chat_reader dialect book menu`, described above. It gives no notes. `chat_reader_open` is its program, and `chat_reader_with` takes any [`Prompting`](../talk/src/prompting.rt) as well, such as a memory of earlier prompts. That one also has to name a type `Kept` ([`Remembering`](src/reading.rt)), any at all. [`recollection`](../recollection) has such a memory as a reader that EVOLVE can choose: `recalling dialect book menu pieces` is equal to today's.

A reader with a prompt of its own can use [`sized`](src/hearing.rt). It takes the prompt as tokens, and settles the budget and the error for a prompt that doesn't fit. `wishes`, `others` and `ignored` read the settings of the menu, `bounded` says whether a request limits its tokens, `ordered` reads the rest of a request as today's reader does, and `refused` words the error that names a field.
