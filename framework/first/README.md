# The first engine

A whole serving engine behind the [connector](../connect). [EVOLVE](../../evolve) selects its parts from [a library](../../library/engine), joins them and proves the result. Nothing here names a part except the selections, whose names end in `log`.

```text
clients ── connect ── the selected engine ── connect ── calling ── the callable
```

| Path | Holds |
| --- | --- |
| [`welcoming`](welcoming), [`welcoming-log`](welcoming-log) | What is asked of an engine for [ordinary clients](#an-engine-for-ordinary-clients), and the parts that were selected for it |
| [`conversing`](conversing), [`conversing-log`](conversing-log) | The same for [chat behind veils](#an-engine-for-chat-behind-veils), and its selection. **The worker is built for this one by default.** |
| [`answering`](answering), [`answering-log`](answering-log) | Chat that [answers five more kinds of request](#an-engine-that-answers-five-more-kinds-of-request), and its selection. It stands beside the default, and you get it only by asking for it. |
| [`tooling`](tooling), [`tooling-log`](tooling-log) | Chat that [serves tool calls](#an-engine-that-serves-tool-calls) for Qwen3, and its selection. It stands beside the default, and you get it only by asking for it. |
| [`drawing-log`](drawing-log) | Another selection for `welcoming`. It doesn't guess the next tokens from the text, and lets the callable draw several in one call where it offers that. For callables where a check of several tokens costs much more than one token, such as [vLLM's with its default attention backend](../../callables/vllm/README.md). |
| [`build`](build) | The whole worker: the realized selection and `prove`. One worker serves every configuration. With `SERVE_CONFIG` it also makes the files of that one beside it, ready for `serve`. The workflow for `build/` branches runs it. |
| [`prove`](prove) | Proving and linking the connector, the provider and the worker around a realized engine. The workflow for `try/` branches runs it, and keeps the workers it builds for a week, as the artifact `workers` with a folder for each. The file `which` in it says which were built and which were left out, because [nothing they rest on had changed](../tools/touched). Those you get from a `build/` branch. Put `model.bin`, `tokens.bin` and `callable.conf` from [`profile.py`](../tools/profile.py) beside it to run it. |
| [`admits`](admits) | For each problem that a worker is built for: the promise it makes (`Promised`), what it assumes (`Admitted`), and the check of that at the start. Another problem needs a crate of its own; `PROBLEM` names it to `build` and `prove`. |
| [`worker`](worker) | What every worker does, in `start.rt` and `Start.antt`: loading the files, opening the callable, saying what is wrong. Beside it, what the worker for most problems promises, and its `main`. |
| [`workers`](workers) | For a problem whose worker reads or promises something else, its own `main` and promise. `prove` lays them over `worker`. |
| [`opened`](opened) | [Workers with open numbers](#numbers-handed-over-at-the-start): what they promise and their own half of the worker, which `prove` lays over `worker` |
| [`guard`](guard) | A problem that takes any back and [plays it against a made-up model](../../library/engine/guard_play), to show replies that stand still and prompts that are read again and again. `log` binds [`live_back`](../../library/engine/live_back/specs/Lib.antt), the back of `conversing-log` and `spreading-log`. `welcoming` binds the back of `welcoming-log`, and `flagged` holds two that have to be flagged. `try` proves and plays them all, `play LOG` plays the back of any log, `build_open` and `play_open` do it for a worker that takes its numbers at the start, and `beside LOG LOG` says at which call two of them part and what each sends there. |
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

## An engine that serves tool calls

[`tooling`](tooling) asks for [`Always_tools`](../../library/engine/tools_answered). Build it with `PROBLEM=tooling SELECTION=framework/first/tooling-log`. The server never runs a tool: the model writes a call, the client runs it and sends the result back in the next request.

**The model** has to write calls in Qwen3's form. Other models have the same markers and another form, so the profile says it, with `"tools": "qwen3"` as in [`qwen3.json`](../../models/qwen3.json). Then [`profile.py`](../tools/profile.py) writes the numbers of the markers into `tools.bin`. Without that file this worker doesn't start (exit 3). Other workers don't read it.

| In the request | What happens |
| --- | --- |
| `tools`, a list of functions | The model sees them in its prompt |
| `tool_choice`: missing, `null` or `auto` | The model decides whether it calls one |
| `tool_choice: "none"` | The model doesn't see the tools |
| `parallel_tool_calls`: missing, `null` or `true` | The model may write several calls in one reply |
| Messages with `tool_calls` or the role `tool` | They go into the prompt in Qwen3's form |

[`fields`](../../library/engine/fields#tool-calls) shows how calls come back, in a stream and whole. `finish_reason` is `tool_calls` if the reply ended by itself or at a stop text, and `length` if it ran out of tokens. The arguments are what the model wrote. Nobody checks that they are valid JSON or fit the tool.

**Refused, with an error that says why:**

* `tool_choice` with `required` or a certain function, also without `tools`: the server can't make the model write a call.
* `parallel_tool_calls: false` with tools: it can't keep the model from writing several.
* Tools that aren't functions.
* Messages with one of the model's own markers in them, such as `<tool_call>`. Otherwise a user could forge a call.
* Function names in earlier calls with other characters than letters, digits, `_` and `-`, or longer than 64.
* Numbers in a tool's description in a form such as `1e-05`, and very deep or very large objects.

**Where the prompt differs from vLLM's:** [`tooled_json`](../../library/engine/tooled_json#where-the-prompt-can-differ-from-vllms) lists it.

**Other requests** are read as in [`answering`](#an-engine-that-answers-five-more-kinds-of-request), with two differences: several text parts in a message are joined with a line break, as in vLLM, and a `tool_choice` that forces a call is refused. The five kinds may also stand in a request with tools.

## Numbers handed over at the start

The numbers of an engine are built in, so another value needs another build and another proof. A worker with **open** numbers is proved once for every value in range, and is told at each start which ones to use. It can be made from any log for `conversing` that binds one engine in a single step, and nobody writes a proof for it:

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
| [`opened/watched`](opened/watched) | Logs whose workers `try` builds with open numbers, as it does for `conversing-log`, when something they rest on has changed. A log put there is all it takes. |
| [`opened/asked`](opened/asked) | Logs that are built when somebody asks: push a branch called `build/asked/NAME` |
| [`opened/admits`](opened/admits), [`opened/worker`](opened/worker) | What is written by hand, once for all of them: the promise, the check of the callables, the worker and its proofs |
| [`opened/refusals`](opened/refusals) | Shows each refusal of a built worker |

**What is promised:** `Always_converses`, word for word, and one more: the engine that explains the worker's log is the one of the selection, with the numbers that the worker read in the places of its own ([`Promised`](opened/admits/specs/Lib.antt)).

**What is made from the selection,** by [`opened.py`](../varying/opened.py), lies in `opened` beside the worker, with a copy of the selection as `made_from`: the problem with the numbers as inputs, their ranges with the check and its words, and the reading of the start frame. Nothing is believed because it is made. The promise stands in the part written by hand. The ranges come from the library's statements, such as `any_gain`, and EVOLVE proves the engine for them, so one that is too wide fails. And a crate of its own, `same`, has to be proved before a worker is linked. It says that the opened engine with the selection's numbers is the selected engine, and that with 1, 2, 3 and so on it is the selected one with its numbers replaced by these one after the other. So no two numbers can change places, not even two with the same value.

A number whose part names a condition without a range in the library is refused by name: one statement there mends it.

**In range means proved, not useful.** The promise says that every reply is right and comes to its end, as long as the callable answers its calls and doesn't fail the same text for ever. It doesn't say when. **Don't serve with `shared_budget.tokens` at 0 or 1**: whoever is first in line takes it all, and a new prompt gets nothing until its turn comes. In the guard's play replies then stood still, and some weren't finished when it was over; played on, they all came to their end. With a budget of a few tokens nothing stood still, but the same requests took several times as many calls. With `self_suffix.min_order` above `max_order` the engine never guesses, so the replies are the same and take far more calls. `fixed_chunk.tokens` at 0 leaves long prompts uncut. So play a choice of numbers in [`guard`](guard) before you serve with it: it flags a budget of 0 or 1 and orders the wrong way round.

When it serves, `serve` prints the numbers in use before the line `ready`, as `numbers {...}`.

`numbers.json` has the names in the order of the start frame, and the worker's SHA-256. `serve` refuses one that was made for another worker, because there the order may be another. Keep the two files together, as `prepare` does.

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

## An engine that answers five more kinds of request

[`answering`](answering) asks for [`Always_answers`](../../library/engine/today_first). Build it with `PROBLEM=answering SELECTION=framework/first/answering-log`. What `conversing` accepts gets the same reply here. Of the requests that `conversing` refuses, it answers these:

* `stop` with 2 to 32 texts, each of 1 to 64 bytes
* `stop` with one text of more than 66 bytes as written, quotes and escapes included, and at most 64 as read
* `stop` as an empty list with white space in it, which stops nothing
* `include_reasoning: true`. No reasoning is shown: the reply is the one without the field.
* `chat_template_kwargs` with `{"enable_thinking": false}`, or an empty object with white space in it

With several stop texts, the reply ends at the one that is complete first, and of two that end together at the one listed first, as in vLLM. The stop text isn't part of the reply.

If the value of `tools`, `stop`, `include_reasoning` or `chat_template_kwargs` isn't served, the error says why. Tools are not served, and thinking can't be switched on. Every other refusal is the same as in `conversing`.

The five kinds count only where `conversing` refuses. So what it accepts and ignores stays so, such as `stop: false`, or `tool_choice: "required"` without `tools`.

Its numbers can't be handed over at the start: `opened.py` writes the promise of `conversing` and no other.

**It hasn't served a real model yet.** So far it has been compared with the worker of `conversing` on a made-up model.

## When the worker stops

| Exit | Why |
| --- | --- |
| 0 | It was asked to |
| 2 | The limits, `model.bin` or `tokens.bin` can't be read |
| 3 | A limit or [a number handed over](#numbers-handed-over-at-the-start) can't be, `model.bin` is from another version, or [`tools.bin`](#an-engine-that-serves-tool-calls) is missing: the line above says so. Without a line, `tokens.bin` and `model.bin` don't fit each other |
| 4 | `callable.conf` can't be read |
| 5 | A callable did not open. Its own message is above. |
| 6 | Whatever started the worker didn't tell it to go on |
| 7 | The first callable is untrusted or has fewer sequences than `capacity`, or `capacity` is above 65536 |
| 8 | The first callable was lost while serving. Start the worker again. |
| 9 | The selected engine isn't made for these callables, such as an engine for one trusted callable with two |
| 10 | The first callable's [menu of settings](../vendor/CALLABLE.md#the-menu) can't be read, or a setting doesn't say what it does to computed state, or one has to keep texts apart and the engine doesn't promise that, or `always_greedy` stands beside a `temperature` that the engine would pass on. The line above says which it was. |
| 11 | No callable could keep what the proof assumes of it, so the worker would promise nothing. `context` may be at most 1,048,566 tokens and the vocabulary 2,147,483,648. A callable may have at most 65,536 sequences, an untrusted one too, and has to offer a mode. If its sequences share one memory, that has to hold them all at full length, because today's engines never give a text back. The line above says which it was. |

## More than one callable

`callable` in the run configuration may be a list. The first is the one the engine relies on. Each may have `"trusted": false`: an engine may use its answers only as guesses that a trusted callable checks. Without that line a callable is trusted, which means that you vouch that it computes the same model.

All trusted callables have to give the same menu of settings. If two differ, none is opened (exit 5), and the message names both and the first difference. A setting travels as its place in the menu, so callables with different menus would read the same words differently.

An engine is proved for what [its problem](welcoming) assumes about the callables. The crate of the same name in [`admits`](admits) checks that once at the start, with a proof that the check is enough. `welcoming` and `conversing` assume one trusted callable and any number of others. [`spreading`](spreading) allows several trusted ones, each with a sequence for every client, and [its selection](spreading-log) shares the requests out among them. It makes [the promise of `conversing`](#an-engine-for-chat-behind-veils), for menus with settings too. Build it with `PROBLEM=spreading SELECTION=framework/first/spreading-log`. If another callable than the first is lost, the worker goes on.

What happens to clients when a trusted callable fails, tried with two copies of a made-up model and many streams at once:

| What fails | What clients see |
| --- | --- |
| The process behind any copy, once | [It is started again](../../callables/process/README.md#failure). Replies are late and unchanged. |
| Any copy but the first, for good | The others take over its open requests. Replies are late and unchanged. |
| The first copy, for good | The replies under way are finished on the others, whole and unchanged. Then the worker ends with exit 8. A new client is refused at once. |

So watch the process of the worker, start it again on exit 8, and give clients a limit on waiting for the first token.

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
