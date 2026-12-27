# Supply a computation

A callable is a shared library with the three functions in [callable.h](callable.h). The [law](../../library/engine/law/specs/Callable.antt) states what they owe. The worker loads the library that its configuration names. A drafter is a second callable with the same interface. Its answers may be wrong.

All words are 32-bit, unsigned and in the host's byte order. The worker makes one call at a time. [Work in flight](#work-in-flight) is optional.

## Open

`callable_open(config, config_bytes, limits, 3, offers, 2)` prepares the computation. `config` holds the bytes that the operator wrote for this callable, which the worker does not read. The limits are the number of sequences, the longest sequence in tokens and the size of the vocabulary. There may be more sequences than requests in progress. Return 0 when ready and any other value on failure. Compile and warm up before you return: a slow first call misleads an engine that goes by time. Every sequence starts empty.

The callable writes two offers.

| Offer | Meaning |
| --- | --- |
| `modes` | How many ways it can carry out a step, at least one. All give the same answers. They may differ in anything else, such as whether the host launches each piece or the device runs on its own. |
| `draw` | The most tokens it can choose and append by itself in one entry. Zero if the worker has to supply every token. |

## Step

`callable_step(mode, batch, batch_words, next, next_words)` carries out one step in a mode below `modes`. `batch` holds entries one after another, each `sequence, source, keep, count, draw, want` followed by `count` tokens. `batch_words` is at most `CALLABLE_WORDS`: 1,048,576 for the entries with their tokens, 393,216 for [texts given back](../../library/engine/shared_memory/README.md#what-a-port-has-to-accept), which only a callable that [shares its memory](#shared-memory) gets, one for the word before the settings, and 1,048,576 for [the settings and notes](#settings-stores-and-reports).

| Word | Meaning |
| --- | --- |
| `sequence` | The sequence to replace, below the first limit. It appears as a `sequence` at most once in a batch. |
| `source` | The sequence whose history to start from, as it was before the step. Often `sequence` itself. |
| `keep` | How many tokens of that history to start with. Zero starts afresh. |
| `count` | How many tokens to append, at least one. |
| `draw` | How many more to append, each being the token chosen at the position before it. At most the offer. |
| `want` | How many answers the worker reads: those for the last `want` of the `count + draw` appended positions. From 1 to `count + draw`, and at least `draw + 1` if `draw` is not zero, so that the worker learns every drawn token and the one after them. |

A sequence that is only a `source` does not change. Nothing here says prefill or decode: those are ways to carry out an entry.

`next` has `want` words for every entry, in the order of the batch and of the positions. Write there the token that the model chooses after the history up to and including the token at each of those positions. The other positions need no logits. The choice is the lowest index with the greatest logit. If an entry fails, write `CALLABLE_FAILED` in all of its `want` words. That is final: the engine gives the request up and does not ask again. That sequence's history is then unknown, and the worker uses it again only with `keep` zero. Sequences that are not in the batch do not change.

Return 0 if the batch was carried out, even if some entries failed. Any other value means that every entry failed.

Batching, padding, caches, paging, placement and devices are the callable's own. Keep no pointer after a call returns.

## Work in flight

A callable needs only the three functions. The connector loads it into a process of its own and calls `callable_step` there, so a long step holds up nobody else, and a crash ends the port and not the worker. Calls to it wait in line.

A library that can take work while it computes also exports these three. The connector then uses them in place of `callable_step`, in that same process.

| Function | Meaning |
| --- | --- |
| `callable_begin(later)` | Called once after `callable_open`. Return a descriptor that `poll` finds readable when there may be something to collect, or -1 on failure. Write 1 to `later` if tokens may name answers that are still to come, else 0. |
| `callable_submit(ticket, mode, batch, batch_words, next_words)` | Take a batch, laid out as for a step, without waiting for it. Copy what you need. Return 0, or any other value if the callable can take no more work, ever. |
| `callable_collect(ticket, count, next, next_words)` | Hand back one finished batch without waiting: write its ticket, how many answers it has and the answers, and return `CALLABLE_ANSWER`. Return 0 if nothing is finished. Return `CALLABLE_FAILED` if the callable is dead. |

* Batches may finish in any order. Each ticket that was taken is handed back once. A batch that failed is handed back with `CALLABLE_FAILED` in each of its words.
* A batch sees every sequence as if the batches submitted before it had been carried out in turn, however they really run.
* The caller collects until it gets 0 before it waits for the descriptor again. The descriptor may be an `epoll` one.
* With `later`, the token `CALLABLE_LATER + p` stands for the choice that the source sequence has after its first `p` tokens. An earlier batch must have asked for that answer. So the next token can be computed before the last one has arrived. If there is no such answer, the entry fails. A callable that writes 1 to `later` promises that every answer is below the vocabulary or `CALLABLE_FAILED`.

`process.so` exports all six, so a model written in Python has them [without doing anything](../../callables/process/README.md).

## Settings, stores and reports

A callable needs none of this. One that has it exports `callable_extras(words, room)`, which is called once after `callable_open`, writes these words in this order and returns how many there are, at most `room`. Zero means failure.

| Words | Meaning |
| --- | --- |
| `sequences` | How many it really has. Without this function it is the first limit. |
| `settings` | The most words of settings that an entry may have |
| `bytes`, and as many words | [The menu](#the-menu), one byte in each word. Zero bytes if it takes no settings. |
| `name, places, lasting` for each store | A store keeps computed texts outside the sequences. Two callables that give the same name promise that each finds there what the other stored. A store of one process alone needs a name that no other callable gives, such as the number of the process that loads the library. `lasting` is 1 if it outlives the process. |

A batch may then have more after its entries: the word 4294967295, for each entry the length of its settings and the settings, and then notes up to the end of the batch. The connector passes all of it on. A callable without `callable_extras` never gets that word: the connector cuts the batch there, so an engine may always send notes.

* **Settings** are what the answer depends on besides the text, such as a temperature, a seed or an adapter. An answer claims to be right for that text under those settings.
* **Notes** ask for something that changes no answer. [Their words](../../library/engine/notes/specs/Lib.antt) are `save` (copy a text to a store, in the order written and all before the entries), `find` (look there for the start of an entry's text; an entry may have several, and the longest that agrees counts), `keep` (leave the entry's text there when it is done) and `tell` (add a report). Leave out any that you cannot follow.
* An entry that hopes to use a stored text spells out its whole text with `keep` zero. Reuse only the part whose tokens, settings and model agree with what you find, and compute the rest. A copy that is missing, was overwritten or cannot be read is no failure.
* The same holds for a sequence. The engine chooses which one to continue by its text alone. Continue its state only if it was computed under settings that give the same state, and compute the text anew otherwise. A temperature or a seed leaves the state as it is, an adapter changes it. Do not offer a setting that changes the state unless you keep to this.
* `want` may be zero if `draw` is zero. The entry is then computed and answers nothing.
* A **report** is any words after the answers that `callable_collect` hands back. `count` includes them. `callable_step` has no room for one. If the notes have a `tell`, the connector itself puts `3, microseconds` before the report, for every callable: the time from the call, or from the answer before it if that came later, to the answer. A call that failed has no report. A callable's own report has at most 4,094 words. With a longer one the connector gives the callable up.
* **Guesses of the callable's own.** A callable with a trained guesser may end its report with `5, query, from, n` and n tokens for each entry it has guesses for. The engine doesn't ask for them. `query` is the entry's place in the batch from 0, texts given back counted along, and each has at most one such line. `from` is the length of the text with the model's own next token. The engine may send the tokens back as guesses. A guess may depend only on its own entry's text and settings: the engine takes that on trust, and the time a reply takes could otherwise tell of other texts.

### Shared memory

A callable needs none of this. Without it, the memory has to hold every sequence at full length.

`callable_memory(words, room)` says that the sequences share one pool. It is called once, after `callable_open`, `callable_begin` and `callable_extras` and before the first batch. It writes two words and returns how many it wrote. More may follow in later versions, so a reader takes those it knows. Zero means that nothing is shared.

| Word | Meaning |
| --- | --- |
| `whole` | How many tokens all texts together may fill. Leave out what the callable needs for itself. |
| `step` | A text takes whole steps, at least 1 token each |

* An entry's text takes `keep + count + draw` tokens, rounded up to a step, from that batch on, also if its answer fails. It does so until its sequence is given back or replaced. Any set of texts whose sum is at most `whole` has to fit, wherever they lie.
* **A text is given back** by an entry whose `keep`, `count`, `draw` and `want` are zero. Such entries stand before all others and name no sequence twice. Nothing is answered for them. A later entry of the same batch may use the sequence anew, with `keep` zero.
* Where notes name an entry by its number, the texts given back count along. If the batch has settings, each of them has its word there too.
* The sum holds after the whole batch, not in the middle of it. So the order is: `save`, give back, shorten, hand out. Shorten every sequence of the batch before any of them grows. A block that a `save` still reads may be used again only when that copy has read it.
* The callable never removes a text by itself. If a batch does not fit, its entries fail.
* A callable that carries out a batch in parts has to keep to this for the whole batch. [`process`](../../callables/process/README.md#failure) asks for a failed batch again in halves, and gives everything back first. Whoever keeps the untouched sequences instead, to save work, has to shorten all of them first, for the whole batch.

An engine that does not share its memory can use such a callable if all its sequences fit at full length.

### The menu

A JSON object that names every setting the callable takes:

```json
{"temperature": {"form": "number", "state": "same"}, "model": {"form": ["base", "adapter"], "state": "compared"}}
```

* `form` is `"number"`, `"text"`, `"anything"` or a list of the only values allowed.
* `state` says what the setting does to computed state, in sequences and in stores. `"same"`: it changes nothing that is computed, like a temperature or a seed. `"compared"`: it changes the state, and the callable compares it before it reuses any. `"apart"`: a text under one value must never be continued from a text under another, whatever the model does, so that clients cannot share. Without `state`, it changes the state and nobody compares it. So say `"same"` where it holds, or requests lose the beginnings they share.

The settings of an entry are words: for each one given, its place in the menu from 0, the number of bytes of its value, and the bytes as the client wrote them. A missing one has no words, and the callable decides what that means.

* Every value of a declared form gets an answer. Move one you cannot use to the nearest you can, or treat it as not given. A value never fails a batch.
* The answer depends only on the text and its settings. Take all chance from the seed, the position in the text and the token, never from a generator that runs on from call to call. A repeated or split call then gives the same token.
* A callable that takes `temperature` should also take `top_p`, `top_k`, `min_p` and `seed`.
* A callable that keeps separate caches for separate clients calls that setting exactly `cache_salt`, with the form `"text"` and the state `"apart"`. A worker starts with an `"apart"` setting only if its engine promises to keep such texts apart. None does yet. Do not make the name configurable: an engine finds the setting by it.

### Schemas

A callable that can hold a reply to a schema has these two settings in its menu, both with the state `"same"`.

| Setting | Form | Value |
| --- | --- | --- |
| `response_format` | `"anything"` | What the client wrote, or an engine for it. `{"type": "text"}` binds nothing. |
| `reply_begins` | `[]`, so no client can give it | `{"from": 812}`: the number of tokens before the reply. The worker adds it, since nothing else in an entry says where the prompt ends. |

* **Types:** `text`, `json_object` and `json_schema` as in OpenAI's API, and `structural_tag`, whose `format` is one of [xgrammar's](https://github.com/mlc-ai/xgrammar/blob/main/docs/structural_tag/structural_tag.md). With it an engine can bind the calls of tools in the model's own form and leave other text free. An entry whose value the callable cannot apply, by its type or its content, fails with `CALLABLE_FAILED`. It is never answered as if the value were not there.
* **Not ready yet:** if the schema is still being prepared, write `CALLABLE_AGAIN` in all `want` words of the entry. Only that entry waits, the others in the batch get their answers. Any other entry never gets this word. The engine asks again later and sends the whole text with `keep` zero. Reuse what the sequence still holds of it, or a long prompt is computed twice.
* An entry that names an answer which was not ready is not ready either.
* Start preparing when you first see a schema, also in an entry with `want` zero.
* No schema may stay unready for ever. After a time of your choice, answer `CALLABLE_FAILED`. Do the same for a schema that you cannot use.
* A schema binds only the choice, not what is computed. So an entry whose last token is still to come can be computed at once, and its choice made when that token is known. If a mask is made on the host, an entry that names an answer still to come gets its choice only after that answer has been read.
* With several answers in an entry, each is chosen under the schema after the tokens before it. After a token that breaks the schema any answer will do.
* Entries are repeated, cut and moved. So take the state of the schema from the tokens of the reply.
* When the reply is complete, only an end token may follow.
* If the model writes its thinking first, the schema must not bind that. The token that ends the thinking belongs to your configuration. Without it, offer no `response_format` for a model whose prompt leaves the thinking open.

## What the answers depend on

An answer must depend on the history alone. It may not depend on which other entries share the batch, on the mode, or on how the history arrived. The worker's guarantees about which text it returns rest on this.

Floating-point arithmetic often falls short of it, because the shape of a computation changes how sums are rounded. Then the guarantees hold only up to that difference: a request can get another reply than the same request would get alone. Everything else the worker guarantees is unaffected.

**This includes guessing.** An engine that guesses the next tokens has several of them checked in one call, and that shape rounds differently from one token at a time. Every token is still the model's own answer in the call that computed it. But in `bfloat16`, where two tokens are almost level, the reply can take another turn there than without guesses. Long replies often do. Where the guesses come from makes no difference: with a real model on a card, guesses from the text and guesses of a trained head changed the replies at the same places, and in `float32` the head's changed none.

Measure the difference before you serve. `check --allow COUNT` from [the checker](../../callables/check/README.md) accepts up to `COUNT` differing answers in each comparison and prints how many there were. Without `--allow` it accepts none. For Qwen3-0.6B on a CPU, `float32` had no differing answers and `bfloat16` had [about one in a hundred](../../callables/torch/README.md#floating-point).

## Close

`callable_close` releases everything. The worker calls it once, after its last step.
