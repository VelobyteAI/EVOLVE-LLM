# The first engine

A whole serving engine behind the [connector](../connect). [EVOLVE](../../evolve) selects its parts from [a library](../../library/engine), joins them and proves the result. Nothing here names a part except the selections, whose names end in `log`.

```text
clients ── connect ── the selected engine ── connect ── calling ── the callable
```

| Path | Holds |
| --- | --- |
| [`welcoming`](welcoming), [`welcoming-log`](welcoming-log) | What is asked of an engine for [ordinary clients](#an-engine-for-ordinary-clients), and the parts that were selected for it |
| [`conversing`](conversing), [`conversing-log`](conversing-log) | The same for [chat behind veils](#an-engine-for-chat-behind-veils), and its selection. **The worker is built for this one by default.** |
| [`sharing`](sharing), [`sharing-log`](sharing-log) | The same for a callable whose sequences [share one memory](#an-engine-whose-texts-share-memory) |
| [`answering`](answering), [`answering-log`](answering-log) | Chat that [answers more kinds of request](#an-engine-that-answers-more-kinds-of-request), and its selection. It stands beside the default, and you get it only by asking for it. |
| [`answering_spread`](answering_spread), [`answering_spread-log`](answering_spread-log) | The same kinds of request [on several cards, each with a memory that its texts share](#several-cards-that-each-share-a-memory), and its selection |
| [`answering_sharing`](answering_sharing), [`answering_sharing-log`](answering_sharing-log) | The same kinds of request [on a card with little memory](#more-kinds-of-request-on-a-small-card), for a callable whose sequences share it, and its selection |
| [`drawing-log`](drawing-log) | Another selection for `welcoming`. It doesn't guess the next tokens from the text, and lets the callable draw several in one call where it offers that. For callables where a check of several tokens costs much more than one token, such as [vLLM's with its default attention backend](../../callables/vllm/README.md). |
| [`build`](build) | The whole worker: the realized selection and `prove`. One worker serves every configuration. With `SERVE_CONFIG` it also makes the files of that one beside it, ready for `serve`. The workflow for `build/` branches runs it. |
| [`prove`](prove) | Proving and linking the connector, the provider and the worker around a realized engine. The workflow for `try/` branches runs it, and keeps the workers it builds for a week, as the artifact `workers` with a folder for each. The file `which` in it says which were built and which were left out, because [nothing they rest on had changed](../tools/touched). Those you get from a `build/` branch. Put `model.bin`, `tokens.bin` and `callable.conf` from [`profile.py`](../tools/profile.py) beside it to run it. |
| [`promised`](promised) | Whether the engine of a log promises [a token from at least every second call](#how-often-a-running-reply-gets-a-token) |
| [`admits`](admits) | For each problem that a worker is built for: the promise it makes (`Promised`), what it assumes (`Admitted`), and the check of that at the start. Another problem needs a crate of its own; `PROBLEM` names it to `build` and `prove`. |
| [`checks`](checks) | Checks at the start that several problems can share, each a crate of its own. A crate in `admits` uses one by its name, and `prove` then builds it in. [`one_text_fits`](checks/one_text_fits) says that the sequences share a memory with room for at least one text of full length. |
| [`worker`](worker) | What every worker does, in `start.rt` and `Start.antt`: loading the files, opening the callable, saying what is wrong. Beside it, what the worker for most problems promises, and its `main`. |
| [`workers`](workers) | For a problem that takes more than the others, its own half of the worker, laid over `worker` by `prove`. `prove` takes the one with the problem's name. To use another problem's, write its name into a file `worker` in the problem's folder in `admits`. If that one doesn't exist, `prove` stops and names the file. |
| [`opened`](opened) | [Workers with open numbers](#numbers-handed-over-at-the-start): what they promise and their own half of the worker, which `prove` lays over `worker` |
| [`guard`](guard) | A problem that takes any back and [plays it against a made-up model](../../library/engine/guard_play), to show replies that stand still and prompts that are read again and again. `log` binds [`live_back`](../../library/engine/live_back/specs/Lib.antt), the back of `conversing-log` and `spreading-log`. `welcoming` binds the back of `welcoming-log`, and `flagged` holds two that have to be flagged. A back that shares memory is played by itself with [a memory of its own](../../library/engine/guard_pool/specs/Lib.antt) that holds two and a half texts of full length, and it warns if a message needs more. `try` proves and plays them all, `play LOG` plays the back of any log, `build_open` and `play_open` do it for a worker that takes its numbers at the start, and `beside LOG LOG` says at which call two of them part and what each sends there. |
| [`profile`](profile) | Reading the facts of a model from `model.bin`: its tokenizer's sizes, its template, its name and its end tokens. [`profile.py`](../tools/profile.py) writes that file: lists of words of four bytes, each after its length. The last entry of the first one is the number of the form that `model.bin` and `tokens.bin` have, and a worker refuses any other than its own. Raise `FORM` in both [the reader](profile/src/lib.rt) and `profile.py` whenever a list is added or a value in either file gets another meaning. |

## What is proved

At every system call, the worker's log is explained by a run of some component that keeps the promise of the problem it was built for (for `conversing`, that it serves chat: [`Always_converses`](../../library/engine/conversing)) with the dialect it opened, the ground it describes and the book of the configuration, and that dialect states the facts of the model, the limits and the table that the worker read. The log shows all three: an opening of `model.bin`, of `/proc/self/fd/5` for the limits and of `tokens.bin`, and the reads that brought exactly these bytes (`Read_in`). So one worker is proved for every model and every limit. [`serve`](../../serve) hands over the limits of the run configuration through a pipe, descriptor 5, six words of four bytes and one more for each [number handed over](#numbers-handed-over-at-the-start). So it writes nothing beside the worker: the directory may be read-only, and several servers can start from it with different limits. If the worker cannot use what it reads, it stops and has served nobody. [`Whole`](worker/specs/Lib.antt) says so without naming the component. EVOLVE writes a function that returns one, and Rattle proves it from the statements in the library.

The promise rests on what the callables offer. A worker starts only if offers exist that satisfy those conditions, and `Whole` carries the proof for the offers that the worker reads off its own callables (`possible`). So the promise isn't empty for want of an offer.

A client who was heard gets everything the engine says to it, unless its connection failed, or the connector cut it while finishing, when no question was out. The log shows such a cut as our own `shutdown` of that client straight after one of the door, and [`Links`](../connect/specs/Links.antt) allows it only while no question waits at a callable (`tire`). That a minute has passed without anything sent is in the code and not in the claim.

The component may be a different one at each moment, as far as the claim says. For a finite run that makes no difference: [`grown`](../connect/specs/Growing.antt) shows that what explains the run's last moment explains every earlier one. That every client gets an end [is not stated for the selected engine](../connect/OPEN.md#an-endless-run-of-a-selected-engine).

[`Always_serves`](../../library/engine/serving/specs/Lib.antt) means `Serves` for every model and every offer of the callable, on two conditions. The model takes any history of valid tokens that fits the context (`Takes_every_prompt`), and the callable offers enough sequences and draws (`Enough`). Nothing checks at run time that the callable keeps to its offer. A model says what it accepts by a function to `Bool`, since EVOLVE's statements are in `Type 0`. An answer of the wrong shape, or with a token outside the vocabulary, counts as a failure that passes, and is asked for again. That every client gets an end also rests on `Patience`: the model does not let the same text go for ever.

The four functions of the callable's host are axioms. They say only that the functions return.

## An engine for ordinary clients

[`welcoming`](welcoming) asks for an engine that `welcome.Always_welcomes`, and [`welcoming-log`](welcoming-log) selects one. Build it with `PROBLEM=welcoming SELECTION=framework/first/welcoming-log`. The host passes a `welcome::Book` beside the dialect and the ground: the model's name as a quoted JSON string, the most tokens a request may ask for, the largest request, and `greedy`.

A request may have any field. What happens depends on its value:

* `null`, `false`, `0`, `0.0`, `""`, `[]` and `{}` ask for nothing, so the field is ignored, whatever it is. `max_tokens` and `max_completion_tokens` are the exception: there only `null` is.
* `model`, `messages`, `stream`, `stop`, `max_tokens` and `max_completion_tokens` are served. A message may have the role `developer`, and its content may be a list of text parts. They are joined with nothing between. vLLM puts a line break between them, so the same request can give another prompt there. `stop` may be a list of one.
* `top_p`, `top_k`, `min_p`, `seed`, `user`, `metadata`, `store`, `service_tier`, `safety_identifier`, `prompt_cache_key`, `parallel_tool_calls` and `tool_choice` can't change a reply at temperature 0 without tools, so they are ignored.
* `stream_options` is served when it holds `include_usage` and nothing else. Every stream carries its token counts, asked for or not: `usage` stands in the last chunk, the one with the `finish_reason`. It does not come in a chunk of its own with empty `choices`, as OpenAI sends it, so a client that looks for the counts only there misses them.
* `temperature` above 0 is refused, unless the operator sets `"always_greedy": true` in the run configuration, which is `greedy` in the book. Then such a request gets the most likely tokens, as at temperature 0.
* Any other field is refused with an error that names it. For a field nobody here has heard of that is the honest side: we can't know what the client expects of it.

A prompt that is too long for the model still gets the bare error of today's front.

## An engine for chat behind veils

[`conversing`](conversing) asks for [`Always_converses`](../../library/engine/conversing), the promise that is to take the place of the others. It is what the worker is built for if you say nothing. It differs from `welcoming` in this:

* **Any back will do**, also one that names answers still to come, such as [`overlapped`](selections/overlapped).
* The error for a prompt that doesn't fit names the limit and both sizes.
* Without `max_tokens`, a reply is only as long as fits into the context.
* If a port has `later`, the promise holds for a model that answers within the vocabulary. The worker doesn't check that. [`process`](../../callables/process/README.md#failure) gives a callable up at its first answer outside.

Requests are otherwise read as above, except for the settings in [the callable's menu](../menu): those reach the callable as the client wrote them. So a `temperature` in the menu is always taken, and a worker with `always_greedy` does not start beside such a menu (exit 10). To have greedy replies always, give the callable `"menu": false`. A callable without a menu leaves `temperature` and the like treated as above. If the menu has `seed` and a request gives none, it gets one of its own: a base picked at random at each start plus the number of the connection. Every reply closes its connection, so the same question asked twice gets two seeds. A client that wants the same reply again sends its own `seed`. In `bfloat16` even that doesn't always give the same reply, because another batch rounds differently. A value beyond what the callable can use, such as a temperature of 5, is moved to the nearest that it can, without an error. [vLLM's callable](../../callables/vllm/README.md#settings) does so. HTTP is the only veil. So the approved promise, [`Always_direct`](../../library/engine/conversing/specs/Direct.antt), [follows](../../library/engine/hosting/specs/Keeping.antt). It has served a real model through vLLM, with temperatures and seeds too.

## An engine whose texts share memory

Today's other engines keep room for a text of full length in every sequence. If most texts are far shorter, most of that memory lies idle. [`sharing`](sharing) asks for an engine that lets the texts share it, and [`sharing-log`](sharing-log) selects one. Build it with `PROBLEM=sharing SELECTION=framework/first/sharing-log framework/first/build`.

* **What it promises:** the same as `conversing`, [`Always_converses_sharing`](../../library/engine/converses_sharing). So every client gets the reply that the model gives, whoever has had to wait.
* **What it needs:** one trusted callable that [tells its memory](../vendor/CALLABLE.md#shared-memory), with room for one text of full length. vLLM's does with [`share`](../../callables/vllm/README.md). If the memory is missing or too small, the worker ends with exit 11 and says so.
* **What to set:** `capacity` to as many requests as shall run at once. It may be more than would fit at full length, that's the point.
* **Who comes in:** a question comes in once its text and all that it may still say fit. So a reply that has begun doesn't stop for want of memory, but a new question may wait for its first token. If clients leave `max_tokens` high and then stop early, few run at once. Setting `max_tokens` close to what replies need lets more in. [`whole_replies`](../../library/engine/whole_replies) in `sharing-log` decides this, and [`room_kept`](../../library/engine/room_kept) in its place takes a number below `100`: the share of the reply that's kept free. With less, more run at once, and replies may stand still for a long time.
* **Why it is so careful:** without this part, everybody comes in whose text fits now. All of them grow, and the younger ones have to stop until older ones are done. In [the guard](guard)'s play, with a memory of two and a half full texts, replies then stood still for a long time in half of the draws. With `room_kept` at `100` it still happened when several clients sent the same long prompt at once. The part that `sharing-log` takes ends that.

**When not to take it:** if all texts fit at full length, take `conversing`. This engine sends one call at a time, guesses no tokens, and doesn't start a question from another one's text. It's for more texts at once than would fit otherwise. With a real small model and a memory that was nearly full, all replies came out the same as one at a time, on a processor and on a card with vLLM's callable. On that card it was compared once with the default, with the same memory for both and a load made to fill it: many questions at once, all different. It wrote more tokens a second, and the first token of a reply came sooner. With a load that leaves memory free, or with a larger model, nothing has been measured.

## Several cards that each share a memory

**You have several cards with the same model, and on each more texts than would fit at full length.** [`answering_spread`](answering_spread) asks for the replies of [`answering`](#an-engine-that-answers-more-kinds-of-request) from several callables, each with a memory of its own that its texts share. Build it with `PROBLEM=answering_spread SELECTION=framework/first/answering_spread-log framework/first/build`.

* **What it needs:** a list of [callables](#more-than-one-callable), all trusted. Each has a sequence for every client and [tells its memory](../vendor/CALLABLE.md#shared-memory).
* **If the memories differ in size,** the worker uses as much on each card as the smallest has. A callable may have more than the engine counts on, never less. The rest of the larger ones stays idle.
* **If their steps differ,** the worker ends with exit 11 and says so. A text rounded to another step can seem smaller than it is to the card. It also ends with 11 if one of them shares no memory or has no room for a text of full length, and with 9 if one is untrusted.
* **Where a request goes:** [`home_or_free`](../../library/engine/home_or_free) in `answering_spread-log` counts the tokens that a card would have to read, and 512 for each request that the card has open. So a long chat stays on the card that has its text, and a short one goes where less is to do. It doesn't see how full a card's memory is.
* **If a card is lost,** it's as with [any engine for several](#more-than-one-callable).

**It has served a made-up model only,** two copies on one machine with a memory each. Every reply was the one that the model gives, also with memory for only four texts of full length, with two sizes, and after a copy was lost. No real model and no card has been tried, and no speed was measured. The numbers can't be [handed over at the start](#numbers-handed-over-at-the-start) yet.

## Numbers handed over at the start

The numbers of an engine are built in, so another value needs another build and another proof. A worker with **open** numbers is proved once for every value in range, and is told at each start which ones to use. It can be made from any log that binds one engine in a single step, for `conversing` and other problems, and nobody writes a proof for it:

```bash
PROBLEM=opened SELECTION=framework/first/conversing-log framework/first/build
```

The run configuration gives every number by its full name:

```json
"numbers": {"ranking.budget": 4294967295, "ranking.share": 64, "fixed_chunk.tokens": 256, …}
```

`numbers.json` beside the worker has the names and what each may be, and `opened/today.json` a whole such block with the log's own numbers. There is no value to fall back on. A number that is missing, unknown, of a part that isn't in this engine, or no whole number is refused before the worker starts, and so are `numbers` for a worker that takes none. The worker refuses what is out of range.

| Path | Holds |
| --- | --- |
| [`opened/watched`](opened/watched) | Logs whose workers `try` builds with open numbers, in a folder named after their problem. A log put there is all it takes. `try` builds one from each `NAME-log` as well. All of them only when something they rest on has changed. |
| [`opened/asked`](opened/asked) | Logs that are built when somebody asks, in folders of the same kind: push a branch called `build/asked/PROBLEM/NAME`. `NAME` may also be a [selection](selections) for that problem. |
| [`opened/worker`](opened/worker) | What is written by hand, once for all of them: what the worker promises beside its problem, its own half of the worker and its proofs |
| [`opened/refusals`](opened/refusals) | Shows each refusal of a built worker |

**What is promised:** what the problem's own crate in [`admits`](admits) says, unchanged, and one more: the engine that explains the worker's log is the one of the selection, with the numbers that the worker read in the places of its own ([`Runs`](opened/worker/specs/Lib.antt)).

**Which problems can be opened:** those that take `dialect`, `ground`, `book` and `menu`, leave one engine open and nothing else, and have a folder in `admits`. A new problem of this kind needs nothing else. The problem of a log is the one it is named after, or the one named in the file `problem` beside it, or the one its folder is named after. If nothing names one, it is refused with the name of the missing file. `FOR` says another one. If a log can't be opened, or EVOLVE doesn't accept it for its problem, `opened.py` says why. Only numbers that the log writes out are opened, and those of `live_back`. In `spreading-log` that's the one of the rule that shares the requests out.

**The guard for open numbers doesn't take `spreading`.** [`build_open`](guard/build_open) refuses it. The usual [guard](guard) plays its log, with the numbers built in.

**What is made from the selection,** by [`opened.py`](../varying/opened.py), lies in `opened` beside the worker, with a copy of the selection as `made_from`: the problem with the numbers as inputs, their ranges with the check and its words, and the reading of the start frame. Nothing is believed because it is made. The promise stands in the part written by hand. The ranges come from the library's statements, such as `any_gain`, and EVOLVE proves the engine for them, so one that is too wide fails. The log also states what each inner part is before the engine is bound, as far as EVOLVE proves it, because EVOLVE lets at most 6 statements rest on each other. If an engine is refused for that reason alone, [`build`](build) says so, for a log written by hand as well. And a crate of its own, `same`, has to be proved before a worker is linked. It says that the opened engine with the selection's numbers is the selected engine, and that with 1, 2, 3 and so on it is the selected one with its numbers replaced by these one after the other. So no two numbers can change places, not even two with the same value.

A number whose part names a condition without a range in the library is refused by name: one statement there mends it.

**In range means proved, not useful.** The promise says that every reply is right and comes to its end, as long as the callable answers its calls and doesn't fail the same text for ever. It doesn't say when. **Don't serve with `shared_budget.tokens` at 0 or 1**: whoever is first in line takes it all, and a new prompt gets nothing until its turn comes. In the guard's play replies then stood still, and some weren't finished when it was over; played on, they all came to their end. With a budget of a few tokens nothing stood still, but the same requests took several times as many calls. With `self_suffix.min_order` above `max_order` the engine never guesses, so the replies are the same and take far more calls. `fixed_chunk.tokens` at 0 leaves long prompts uncut. So play a choice of numbers in [`guard`](guard) before you serve with it: it flags a budget of 0 or 1 and orders the wrong way round.

**If many long prompts with short answers come at once, a larger `shared_budget.tokens` is worth a try.** It says how many prompt tokens a call may read, 512 in the default. With 2,048 such a load ran a little faster with a small model, and other loads hardly changed. The price is that a running reply waits for the whole call, so it pauses longer while long prompts are read. With a large model we expect that to show, but haven't measured those pauses. So the default stays as it is.

When it serves, `serve` prints the numbers in use before the line `ready`, as `numbers {...}`.

`numbers.json` has the names in the order of the start frame, and the worker's SHA-256. `serve` refuses one that was made for another worker, because there the order may be another. Keep the two files together, as `prepare` does.

## How often a running reply gets a token

Some engines promise that a running reply gets a token from at least every second call, as long as everybody fits. `serve` says before the line `ready` whether that holds for the configuration it was given:

| Line | Meaning |
| --- | --- |
| `promised: ...` | The engine promises it, and everybody fits |
| `not promised with so many sequences at this length: ...` | The engine promises it only where everybody fits, and here they may not. It serves all the same. Fewer sequences or a shorter `context` bring the promise back. |
| no such line | Nothing of the kind was found for this engine. That doesn't say that replies stand still. |

[`promised`](promised) asks EVOLVE for each selection whether [`Keeps_answering`](../../library/engine/pauses) follows for its back, and `prove` puts the answer beside the worker as `promises.json`. If the question can't be asked, `prove` ends with the reason. The worker checks at the start whether [everybody fits](../../library/engine/everybody_fits). It is a word and no refusal.

It speaks of tokens and calls, not of time, and not of what a client can read: the front [may hold letters back](../../library/engine/pauses/README.md).

## Requests that are refused for their form

Some clients send these by themselves, whatever the program asked for. The error for status 400 speaks of `Content-Length` and JSON in each case.

| In the request | Who sends it | Status |
| --- | --- | --- |
| `HTTP/1.0` | nginx before 1.29.7 as a proxy, unless told otherwise | 404 |
| A `Host` with an underscore, or an IPv6 address | Any client, if the server is called so, as `my_llm` with Docker Compose | 400 |
| `Upgrade: h2c` | Java's own `HttpClient` without TLS, unless set to HTTP/1.1 | 400 |
| `Expect: 100-continue` | curl up to 7.68 for a body above 1 kB, later ones above 1 MB; .NET Framework | 400 |
| `Transfer-Encoding: chunked` | Programs that don't say how long the body is, such as Node's `http.request` without a length | 400 |
| A header name twice, or bytes beyond ASCII in a value | Few | 400 |

curl of today, Python's `openai` and `requests` and Node's `fetch` send none of them. `GET` requests are only refused for `HTTP/1.0`. [nginx with the right lines](../../PROXY.md#nginx) takes care of the first five.

## An engine that answers more kinds of request

[`answering`](answering) asks for `Always_answers_by` of [`answers_by`](../../library/engine/answers_by). It has the list of [`kinds`](../../library/engine/kinds): a list of what the engine may treat differently from `conversing`, one entry for each kind of request. Another kind is another entry. Build it with `PROBLEM=answering SELECTION=framework/first/answering-log`.

Such an entry also says when a request has to be treated as before. An entry marked `optional` may be left out by a selection, so one problem can have several.

**In what it differs from the default, `conversing`:**

| Request | Default | Here |
| --- | --- | --- |
| One of the five kinds below | Error 400 | Answered |
| `tools`, a tool message or an assistant message with tool calls, for a model that writes calls as Qwen3 does | Error 400 | Answered, with the calls in fields of their own |
| Tools together with a `response_format` other than text | Error 400 | Error 400 that says why |
| A value of `tools`, `stop`, `include_reasoning` or `chat_template_kwargs` that isn't served | Error 400 that names the field | Error 400 that says why, too |
| `response_format` that isn't valid JSON, has no known type, or has a schema with one of [five keywords](#schema-keywords), where the callable offers the field | Whatever the callable does with it | Error 400 that says why |
| `POST /v1/completions` | Error 404 | Answered |
| `include_reasoning: true`, for a model whose template opens the thoughts, such as the DeepSeek distill | Error 400 | Answered, with the thoughts in `reasoning` |
| `chat_template_kwargs` with `{"enable_thinking": true}`, for Qwen3 | Error 400 | Answered, and the model thinks |
| A message with two or more text parts | The parts joined with nothing between | The parts joined with a line break, as in vLLM |
| Any other | | The same as by default |

**The first entry is five kinds that `conversing` refuses.** What `conversing` accepts gets the same reply here:

* `stop` with 2 to 32 texts, each of 1 to 64 bytes
* `stop` with one text of more than 66 bytes as written, quotes and escapes included, and at most 64 as read
* `stop` as an empty list with white space in it, which stops nothing
* `include_reasoning: true`. If the model thinks, the fifth entry shows its thoughts. If it doesn't, the reply is the one without the field.
* `chat_template_kwargs` with `{"enable_thinking": false}`, or an empty object with white space in it

With several stop texts, the reply ends at the one that is complete first, and of two that end together at the one listed first, as in vLLM. The stop text isn't part of the reply.

If the value of `tools`, `stop`, `include_reasoning` or `chat_template_kwargs` isn't served, the error says why. Every other refusal is the same as in `conversing`.

The five kinds count only where `conversing` refuses. So what it accepts and ignores stays so, such as `stop: false`, or `tool_choice: "required"` without `tools`.

**The second entry is a reply in JSON.** If the callable offers `response_format`, the schema is checked before the callable gets it. One that isn't valid JSON or has no known type is refused with an error 400 that says so. For the others the callable is told where the reply begins. A request without the field, with `null`, or with `{"type": "text"}` is treated as if this entry weren't there: [`stays_ruled`](../../library/engine/json_kind/specs/Asking.antt) proves it for a request that doesn't ask.

<a id="schema-keywords"></a>**Five keywords are refused, at any depth of the schema:** `multipleOf`, `uniqueItems`, `contains`, `minContains` and `maxContains`. The error 400 names the one it found. `strict` changes nothing in all this, whether it's `true`, `false` or missing. **Every other keyword goes to the callable unchecked, and it may have no effect.** vLLM's grammar accepts some that it doesn't apply, such as `not`, `if` with `then`, `dependentRequired`, a misspelt keyword, or a limit beside `$ref`, `enum` or `anyOf`. A reply can then break the schema, and neither the client nor the log is told. So a client that relies on such a rule has to check the reply itself.

**The third entry is tools.** A reply with an open call never ends as finished by itself, whatever ended it. [`tools_kind`](../../library/engine/tools_kind) says what else is promised, and [`whole_calls`](../../library/engine/whole_calls) what a client gets for an open call and where vLLM does otherwise. The entry is `optional`, so a selection may leave it out.

* **Served:** `tools`, `tool_choice` with `auto` or `none`, tool messages, assistant messages with tool calls, several stop texts, streaming.
* **Refused with the reason:** `tool_choice` with `required` or a named function, `parallel_tool_calls: false`, and tools together with a schema or `json_object`.
* **Not looked at:** `strict` in a tool's function, also when it's `true`. The arguments of a call aren't held to the tool's schema, so the client has to check them.
* **`finish_reason`** is `length` for a reply that breaks off inside a call, also if no tokens ran out.

**The fourth entry is `/v1/completions`:** a prompt that goes to the model as it stands, without the chat template. [`completions_kind`](../../library/engine/completions_kind) says what is promised. This entry can't be left out.

* **Served:** `prompt` as one text or as token ids, `max_tokens` (16 if it isn't given, as in vLLM), `stream`, `stream_options`, up to 32 `stop` texts, `ignore_eos` and the callable's settings.
* **Token ids** are one list, `[1, 2, 3]`, or a list with one such list in it, as lm-eval sends them. They go to the model as they stand, without a start token, as in vLLM. An id outside the model's vocabulary is refused. [`completions_ids`](../../library/engine/completions_ids) says the rest.
* **Several stop texts** end the reply as in chat: at the one that is complete first. [`completions_stops`](../../library/engine/completions_stops) says how. With a model that thinks, the thoughts are plain text here, so a stop text counts in them too.
* **Refused, with the field's name:** several prompts at once, `echo`, `suffix`, `logprobs`, `best_of` and `n` above 1, `messages` and tools.
* **Markers are read as tokens.** The model's own markers in a prompt, such as `<|im_start|>`, count as in vLLM. So on this path a client can write any turn, also one of the system. In chat they are refused as before.
* **Thoughts are part of the text,** tags included, as in vLLM. Only special tokens such as `<|im_end|>` are left out. In chat they are left out unless a client asks for them, as the fifth entry says.
* **A schema or `json_object` is refused for a model with thinking tags,** so for Qwen3 too, and together with `ignore_eos`. In chat it's served. The callable applies a schema only once the thoughts have ended, and in a completion that may never happen. If the model has no such tags, don't set `thinking_ends` in the callable: the worker can't see that setting, and a completion might then go out without its schema.
* **The start token stands before the prompt** where the model has one, as the DeepSeek distill does, unless the prompt already begins with it. The worker takes it from the model's template: the first token of its opening, if no turn begins with it. It doesn't look at the tokenizer's `add_bos_token`. **vLLM 0.34.0 with transformers 5.22.2 leaves the start token out,** also for a model whose settings ask for it, as this distill's do. So a reply to a text prompt can differ from vLLM's. With token ids the client decides itself. If a client writes the token at the beginning of a text, it stays at one, here and with these versions of vLLM too.

**The fifth entry is thinking.** It's made of several kinds, among them [`thinking_kind`](../../library/engine/thinking_kind), [`thinking_switch`](../../library/engine/thinking_switch) and [`tools_thinking`](../../library/engine/tools_thinking).

**With tools, a whole call written inside the thoughts reaches the client as a real call,** also one that the model only considers, and a client may carry it out. That's so when the thoughts are hidden too: the client then gets a call without seeing where it came from. By reading, vLLM does the same.

* **Shown:** the thoughts come in `reasoning`, in the message and in the stream, as in vLLM. With the DeepSeek distill, which always thinks, a client asks for them with `include_reasoning: true`; without the field they stay hidden. In vLLM they are shown unless a client says otherwise.
* **Switched on:** Qwen3 thinks if the request says `{"enable_thinking": true}`, and its thoughts are shown unless `include_reasoning` is `false`. Without the switch it doesn't think. In vLLM it thinks unless told otherwise.
* **`max_tokens`** counts the thoughts and the answer together. Stop texts are only looked for in the answer; vLLM looks in the thoughts too.
* **With tools** the thoughts end at `</think>` or at `<tool_call>`, whichever comes first. Thoughts that only speak of `<tool_call>` end there, with the rest of them in the answer. By reading, vLLM does the same.
* **Beside a schema or `json_object`:** a model that always thinks, such as the DeepSeek distill, is served with its thoughts and the reply in the format. The callable sees to the format, from behind the thoughts on (`thinking_ends`); that isn't proved here. For Qwen3 the switch together with one of them is refused with the reason, and so are more fields in `chat_template_kwargs`. That error still names `false` as the only value for `enable_thinking`, though `true` is served.
* **Not for Qwen4.** Its tokenizer marks the thinking tags as special, so they're left out of the text and nobody could see where the thoughts end. The switch stays refused there.

**The sixth entry is text parts.** A message with two or more of them is read as one text, the parts joined with a line break, whatever the model. [`parts_joined`](../../library/engine/parts_joined) says how. A message with a part that isn't text is refused. **An empty part counts here:** a line break stands beside it, also where tools are offered. vLLM drops it, so there the prompt differs.

**Only for models that write their calls as Qwen3 does.** The worker finds the [markers](../../library/engine/tool_marks) in the model's table, and they don't show how a model uses them: Qwen3-Coder has the same ones and writes its calls another way. So `serve` checks it, by two files:

| File | Written by | Says |
| --- | --- | --- |
| `needs.json` | [`prove`](prove), beside each worker | What the worker needs of its model, from the `needs.json` of its problem in [`admits`](admits), and the worker's SHA-256 |
| `forms.json` | [`profile.py`](../tools/profile.py), beside `model.bin` | `"tools": "qwen3"` if the model's profile says so, its chat template is, by its SHA-256, the one that was compared, and the prompt ends as it did then, with an empty think block. `"tools": "none"` if the model lacks one of the markers: then the worker refuses requests with tools by itself, and serves all others. |

If they don't fit, `serve` ends with exit 3 before the worker starts. Nothing of this is proved, and **a worker that is started without `serve` isn't checked**. If `needs.json` is missing, `serve` says so and goes on. `prepare` copies it, so keep it beside the worker.

Its numbers [can be handed over at the start](#numbers-handed-over-at-the-start) as those of `conversing-log`: `PROBLEM=opened SELECTION=framework/first/answering-log`.

**With the first three entries it has served a small real model,** Qwen3-0.6B in float32, always with the most likely token, through `serve` and the [vLLM callable](../../callables/vllm) with `"schemas": true`. Replies with several stop texts were the plain reply cut at the right place. Every reply under a schema that came to its end kept to it, whole and streamed: objects, nested objects, arrays, fixed choices, patterns, shared definitions and `json_object`. Every call for a tool had an offered name and a JSON object as its arguments, also with two calls in one reply and in second turns with results. A reply broken off inside a call, by a stop text, by `max_tokens` or by the model's own end, was never marked `tool_calls`. The model's own end inside a call was put in by the script. Requests with tools, with stop texts and plain ones, served side by side, each got the reply they get alone, and so did requests with schemas beside plain ones. The refusals were as the table says, with the field named, except that a schema only the compiler refuses gets an error 500. Not tried: a larger model, bfloat16, a temperature above 0, and a model that thinks first together with a schema.

**`/v1/completions` has served the same small model.** vLLM's own benchmark was the client, many requests at once and with `ignore_eos`: every one was answered, none was refused, and both sides counted the same tokens. In float32, always with the most likely token, the replies were those of vLLM's own server: the same text, the same `finish_reason` and the same counts, whole and streamed, also for prompts with a turn written out by hand. Not tried there: a larger model, a `temperature` above 0, a model with a start token, and a schema.

**Thinking, the text parts, and token ids and several stop texts on `/v1/completions` have served it too,** in float32 and always with the most likely token, beside vLLM's own server. Thoughts shown, hidden and switched off, tools beside thoughts, stop texts and ids gave the same thoughts, texts, calls, `finish_reason` and counts, whole and streamed, to the end and cut off. Two things differed. The one was a message with an empty text part, as said above. The other was white space: if the model writes only line breaks between its thoughts and a call, they come as `content` here, and vLLM leaves them out unless it streams. lm-eval was a client, with a few questions of gsm8k as token ids: its replies were the same from both servers. That says nothing about how well the model answers.

**The real DeepSeek distill of 1.5B has served chat, token ids and several stop texts,** also in float32, with the most likely token and beside vLLM's own server. Its thoughts shown and hidden, beside schemas and `json_object`, messages in several text parts, ids, and stop texts after prompts given as ids gave the same thoughts, answers, `finish_reason` and counts, whole and streamed. Without `include_reasoning` its thoughts stay hidden here, and vLLM shows them; the answer was the same. Every reply under a schema that came to its end kept to it. Not tried with thinking: a larger model, and a temperature above 0.

## More kinds of request on a small card

**It's for one card with little room, whose clients need tools, JSON or `/v1/completions`:** the card can't hold a text of full length for every request that is to run at once. [`answering_sharing`](answering_sharing) joins the front of `answering` to the back of `sharing`. Build it with `PROBLEM=answering_sharing SELECTION=framework/first/answering_sharing-log framework/first/build`.

* **What it promises:** [`Always_answers_sharing`](../../library/engine/answers_sharing), that is what `answering` promises, over a memory that the sequences share. The list of kinds is the same, and so is [what is served and what is refused](#an-engine-that-answers-more-kinds-of-request).
* **What it needs:** what [`sharing`](#an-engine-whose-texts-share-memory) needs of its callable, with the same exit 11 if the memory is missing or too small, and what `answering` needs of its model, by `needs.json`. With vLLM's callable set `share`, and `schemas` too for replies in JSON.
* **Who comes in:** as in `sharing`, a question comes in once its text and all that it may still say fit. A completion without `max_tokens` counts with 16 tokens, a chat without it with all that its context leaves. So set `max_tokens` in chat, or few run at once.

**It has served a small real model on a small card,** Qwen3-0.6B in float32, always with the most likely token, through vLLM's callable with `share` and `schemas`. Tools, JSON, `/v1/completions` and plain chat came all at once, whole and streamed, with memory for only a few of them. Every reply was the one it gets alone, and every JSON text that came to its end kept to its schema.

* **As selected, no running reply ever lost its text.** Only texts of finished ones were given back.
* **With less room kept on purpose,** in a worker built for the trial, running replies did lose their text. Calls, JSON and plain texts were taken up again in the middle, and every reply was still the one it gets alone.
* **No gain in speed is shown.** Nothing was compared for that. Not tried either: a larger model, bfloat16, and a temperature above 0.

**When not to take it:** if all texts fit at full length, take `answering`. This engine sends one call at a time and guesses no tokens, as `sharing` does, so expect it to be slower where there's room. If your clients only chat, `sharing` is enough.

## When the worker stops

| Exit | Why |
| --- | --- |
| 0 | It was asked to |
| 2 | The limits, `model.bin` or `tokens.bin` can't be read |
| 3 | A limit or [a number handed over](#numbers-handed-over-at-the-start) can't be, or `model.bin` is from another version: the line above says so. Without a line, `tokens.bin` and `model.bin` don't fit each other. `serve` ends with 3 as well if the folder [isn't whole](#is-the-folder-whole). |
| 4 | `callable.conf` can't be read |
| 5 | A callable did not open that isn't [`optional`](#start-without-a-card-that-is-gone), or none opened. Its own message is above. |
| 6 | Whatever started the worker didn't tell it to go on |
| 7 | The first callable that opened is untrusted or has fewer sequences than `capacity`, or `capacity` is above 65536 |
| 8 | Every trusted callable was lost while serving. Start the worker again. |
| 9 | The selected engine isn't made for these callables, such as an engine for one trusted callable with two |
| 10 | The first callable's [menu of settings](../vendor/CALLABLE.md#the-menu) can't be read, or a setting doesn't say what it does to computed state, or one has to keep texts apart and the engine doesn't promise that, or `always_greedy` stands beside a `temperature` that the engine would pass on. The line above says which it was. |
| 11 | No callable could keep what the proof assumes of it, so the worker would promise nothing. `context` may be at most 1,048,566 tokens and the vocabulary 2,147,483,648. A callable may have at most 65,536 sequences, an untrusted one too, and has to offer a mode. If its sequences share one memory, that has to hold them all at full length, because today's engines never give a text back. The line above says which it was. |

### Is the folder whole?

The worker takes `model.bin` as it is. If a copy broke off, words of the model's template can be missing, and the worker would answer another prompt than the client sent. So [`profile.py`](../tools/profile.py) writes `whole.json` last, with the SHA-256 of `model.bin`, `tokens.bin` and `forms.json`, and `serve` compares them before it starts the worker. If one is missing, cut or changed, `serve` ends with exit 3 and names it: copy the folder again or prepare it again. `callable.conf` isn't compared, so you may edit it.

* **Without `whole.json`** `serve` goes on and says that it can't tell. A folder prepared before this has none, but neither does a copy that broke off at that file. Prepare it again to be sure.
* **A worker that is started without `serve` isn't covered.**

## More than one callable

`callable` in the run configuration may be a list. The first has to be trusted. Each of the others may have `"trusted": false`: an engine may use its answers only as guesses that a trusted callable checks. Without that line a callable is trusted, which means that you vouch that it computes the same model.

All trusted callables have to give the same menu of settings. If two differ, none is opened (exit 5), and the message names both and the first difference. A setting travels as its place in the menu, so callables with different menus would read the same words differently.

An engine is proved for what [its problem](welcoming) assumes about the callables. The crate of the same name in [`admits`](admits) checks that once at the start, with a proof that the check is enough. `welcoming` and `conversing` assume one trusted callable and any number of others. [`spreading`](spreading) allows several trusted ones, each with a sequence for every client, and [its selection](spreading-log) shares the requests out among them. It makes [the promise of `conversing`](#an-engine-for-chat-behind-veils), for menus with settings too. Build it with `PROBLEM=spreading SELECTION=framework/first/spreading-log`. As long as one trusted callable is left, the worker goes on. If you write an engine for several trusted ones, let it use each of them: the worker doesn't end when the first is lost, so an engine that asks only that one would refuse every request from then on.

What happens to clients when a trusted callable fails, tried with two copies of a made-up model and many streams at once:

| What fails | What clients see |
| --- | --- |
| The process behind any copy, once | [It is started again](../../callables/process/README.md#failure). Replies are late and unchanged. |
| Any copy, for good, while another is left | The others take over its open requests. Replies are late and unchanged. |
| The last copy, for good | The replies under way end with an error. Then the worker ends with exit 8. A new client is refused at once. |

So watch the process of the worker, start it again on exit 8, and give clients a limit on waiting for the first token.

### Start without a card that is gone

If one callable doesn't open, the worker doesn't start. Two settings beside `library` change that, each for its own callable:

| Setting | What it does |
| --- | --- |
| `"optional": true` | If this callable doesn't open, the worker starts with the others. |
| `"open_seconds": 600` | If it hasn't opened after 600 seconds, it counts as one that doesn't. Its processes are ended. Without it the worker waits for as long as opening takes. |

* **Set `open_seconds` well above the time that your model takes to load.** All callables start together, and the time counts from there.
* **Look at what the worker prints at the start.** It names the line of `callable.conf` on which the missing one stands, and there are three lines for each. Those behind it count one lower. A path with a typing error looks the same as a card that is gone: the message above says that a file is not there.
* **Fewer cards take the same clients.** The missing one comes back only when the worker is started again.
* **At least one trusted callable has to open,** and before the first untrusted one in the list. So put the trusted ones first. If all are gone, the worker ends with exit 5, and with 7 if an untrusted one is then the first.
* **An engine that needs a second callable has to do without it.** [`drafted`](../../library/engine/drafted) then guesses nothing, and its replies are the same.

### Search for another one

Asked for a whole engine for several callables, `candidates` finds nothing: the search reaches its limit first. So write the engine out and leave one place open, or two. Here it's the rule that shares out the requests:

```bash
problem=$PWD/framework/first/spreading
term=$(tr -s '\n ' ' ' < framework/first/spreading-log | sed -E 's/.*\(bind engine (.*)\)\) ?$/\1/')
framework/first/build ask -p "$problem" candidates 3 "(engine ${term/(least_loaded.least_loaded 4)/router})"
```

It prints logs within seconds, 64 at most. `--budget 200` before `candidates` allows more. Most of them differ only in the numbers of one rule, so to see every rule once, ask [`instead`](INSTEAD.md) for `least_loaded`. **Stay at depth 3:** deeper, the search finds nothing and takes minutes.

This works because [`spread_live`](../../library/engine/spread_live) says that `live_back` may run on each callable. For a back of your own the log has to say so, since the search doesn't prove it by itself. [`spread_ahead`](selections/spread_ahead/log) does that for another one: `name` gives the back a name, and the `state` steps show what each callable's back needs. Take all steps but the last as the log to start from:

```bash
log=framework/first/selections/spread_ahead/log
term=$(tr -s '\n ' ' ' < "$log" | sed -E 's/.*\(bind engine (.*)\)\) ?$/\1/')
tr -s '\n ' ' ' < "$log" | sed 's/ (bind engine .*/)/' > steps
framework/first/build ask -p "$problem" -l steps candidates 3 "(engine ${term/(least_loaded.least_loaded 4)/router})"
```

If a log is refused as unproved, `lacking` with the fact from the refusal says what is missing.

## Build and run

```bash
git submodule update --init evolve
SERVE_CONFIG=configs/qwen3-cpu.json framework/first/build
```

`RATTLE_SDK` is the toolchain, `ASSET_PYTHON` a Python with the Unicode version of the tokenizer and `RUN_RESULTS_DIR` an empty directory for the result. The submodule is the only statement of the EVOLVE version used here. `serve` and `measure` run the result. `EVOLVE_HOME` keeps what was proved for the next build.

With arguments, `build` passes them to EVOLVE with the same libraries:

```bash
framework/first/build admit NAME
```

## Choose an engine

```bash
framework/tools/places conversing
```

1. [`places`](../tools/places) keeps the front that the present selection has, leaves its back open, and lists each place in the back once, with everything in the library that fits it. Asked for a whole engine for `conversing` or `spreading`, EVOLVE reaches its limit before it gets there. For `welcoming` it does get there: `framework/first/build ask -p "$PWD/framework/first/welcoming" parts 4` also lists what fits in the front, such as a rule that refuses requests. `values` are finished choices. A `fit` is a part with open settings, and `from` says at which place each of them is chosen. Pick one entry for each place and write them as one term.
2. Ask for the selection of that engine:

   ```bash
   framework/first/build ask -p "$PWD/framework/first/conversing" candidates 5 '(engine TERM)'
   ```

3. Put the `(log …)` it prints into a file. Build the worker with `SELECTION` set to that file, or let [GitHub](../../START.md) do it.

Without a term, `candidates` lists whole engines. Every setting multiplies that list, and it has a limit and may be cut, so an engine that is missing from it may still exist.

**The easier way is to start from an engine that works** and ask what else could stand in the place of one of its parts. [`framework/tools/instead`](INSTEAD.md) does that, for one card and for several.

To use a part that is proved equal to another one, choose the engine with the other one first and exchange it afterwards. `remembering`, for example, is equal to `front`. The refusal gate is proved around `front`, so an engine that names `remembering` inside the gate from the start is refused. With `front` in the log, one more line exchanges it:

```
(rewrite SITE remembering.front_remembers 0 forth (pieces 256))
```

`SITE` is the place of `front` in the engine. `offers` lists the places where a part can be exchanged.

In an engine for `conversing`, the reader is exchanged instead, and `SITE` is the place of `conversing.chat_reader`:

```
(rewrite SITE recollection.chat_recalls 0 forth (pieces 256))
```
