# A computation in another process

`process.so` starts the command in its configuration and passes every call to it. The configuration is a JSON object with `command`, a list of strings. The child receives the whole object, so its own settings go beside `command`.

```json
{"command": ["python3", "callables/process/serve.py", "callables/torch/model.py"], "model": "Qwen/Qwen3-0.6B", "dtype": "float32", "device": "cpu"}
```

Relative paths start at the worker's working directory.

## Settings

These are `serve.py`'s own. Everything else in the object goes to the model's file.

| Setting | Meaning | Without it |
| --- | --- | --- |
| `budget` | The most tokens in one pass. Longer calls take several. | 2048, or the number of sequences if that is more |
| `draw` | The most tokens it offers to choose by itself in one entry | 16 |
| `menu` | `false`: the worker isn't told of the settings that a request could have | `true` |
| `pass_seconds` | [How long one pass may take](#failure) before the process is ended and started again | No limit |

## What a Python file provides

[serve.py](serve.py) loads the file named after it and calls `open(config, limits, budget)`, which returns a function and the number of modes. `config` is the object above without `command`, `budget`, `draw` and `menu`, which are `serve.py`'s own. Compile and warm up everything before `open` returns: no request comes before that, and a slow first call misleads an engine that goes by time. The function is `forward(mode, moves, rows)`.

* `moves` lists `(source, target, keep)`. Copy that much state between sequences, all as it was before the call, before anything else.
* `rows` lists `(sequence, history, tokens, want, settings)`. `settings` are the words of the settings, empty if there are none. A file that takes some says so with a dictionary `MENU` in the form of [the menu](../../framework/vendor/CALLABLE.md#the-menu). With `"menu": false` in the configuration the worker is not told of it. A file that can't do without its menu has a function `needs_menu(config)`, which returns the reason, or `None`. Such a worker is then refused, also at a host that others use already. For a setting with the state `"compared"`, `serve.py` does the comparing: `history`, a copy and a text from a store always come from the same value. A missing one counts as the first name in the setting's list. The state of `sequence` already covers `history`, which is always all that the sequence holds after the moves and any `carry`, or a start of it. Discard anything beyond it. A sequence that failed starts again with an empty `history`. `history` is the one list that `serve.py` keeps for the sequence, not a copy: do not change it, and copy what you need after returning, because it grows. Work that depends only on its length then costs the same for a long text as for a short one.
* Return one list per row with the choices after its last `want` tokens, or `None` for a row that failed. `want` can be zero when a long entry is split. An exception means that the call could not be carried out: [its rows are asked again in parts](#failure). Return `None` for a row that is itself at fault, because that is final. Return `False` for a row whose [schema is not ready yet](../../framework/vendor/CALLABLE.md#schemas): its tokens count as computed, and when the engine asks again, `serve.py` feeds only what is missing. If another call has failed meanwhile, `process.so` has given every text back, and all of it is computed anew.

`forward` may also return a function, once the computation is launched. `serve.py` calls it until it gives something other than `None`: the lists. It must not wait. Such a file is given one more call before it has given its lists. A row of that call may have the tokens `[-1]`, which stands for the last choice of its own sequence in the call before, not yet told. A file that returns lists never sees `-1` and never has two calls at once.

**Calls that needn't wait for each other.** Without more, calls are told in the order in which they were launched. So a call that is computed waits for an older one that isn't, for example one that reads a long prompt. A file whose computation can finish calls in another order gives the function an attribute `ready`: a function that says, without doing any work, whether the lists are there. `serve.py` then keeps every call open that has it, looks at all of them each time, and tells each as soon as it is ready, unless it shares a sequence with an older open call. If none is ready it calls the oldest one's function, once, and that has to bring all open calls forward. That function may take as long as the device needs for one step. So after telling a call, `serve.py` waits for the engine's next one for up to an eighth of that time before it calls such a function again. Otherwise the new call would only be seen a step later. Lists are asked for out of turn, so what a call returns may not rest on the order of asking. A sequence is in at most one open call that is not told when it is launched again. [streams.py](../vllm/streams.py) has it. A call with stores' notes, with several passes or without the attribute waits for all before it, as ever. So a `save` copies what its sequence holds after every earlier call.

If the file has a trained guesser, that function can have an attribute `guesses`, set by the time it gives the lists: a dictionary from the row's place in `rows` to `(from, tokens)`. `from` is the length of the text with the model's own next token, and `tokens` are the guesses behind it. `serve.py` puts them last in the report as `5, query, from, n` and the n tokens. `query` is the entry's place in the batch from 0, and texts given back count along. An entry that failed, has to be asked again or wants no answer has no line, and one computed in several passes tells the guesses of its last. A guess may depend only on its own entry's text and settings: nobody checks that, and the time a reply takes could otherwise tell of other texts.

A file that can keep computed state outside the sequences returns two more values: a list of its [stores](../../framework/vendor/CALLABLE.md#settings-stores-and-reports) as `(name, places, lasting)`, and a function `carry(source, target, length)`. It copies the first `length` tokens' state from one place to another. A place is a pair of a store and a number in it, and store 0 is the sequences. [torch](../torch/README.md) is an example. Two callables that give a store the same name promise to share it, so name a store of this process alone `config["store"]`. `serve.py` puts a number there that no other process has and that stays the same when the child is started again.

A file that finds a stored text again by itself, from the text alone, gives `carry` the attribute `recalls`, set to true. `serve.py` then only tells it which sequence to keep in which place, with the length of its text, and leaves out every `find`. The length 0 empties the place, as when a worker ends and another one uses the same model. Such a call doesn't wait for the ones before it, so the sequence may still be computing its last tokens. Its text comes back whole, with nothing before it. [streams.py](../vllm/streams.py) does this.

`serve.py` does the rest. It remembers which text is where, carries out `save`, `find` and `keep`, compares tokens and `"compared"` settings, takes the longest text that agrees if that is more than the entry keeps, and computes the remainder. A `length` of zero empties the place. If `carry` raises, that place counts as empty and nothing is lost but time. The same holds if it returns `False`, which says that there is no room for the copy. When a worker leaves it prints how many copies it made and how many had no room. A copy may start from a text in a store or in a sequence. [blocks.py](blocks.py) keeps the books for a file whose stored texts share one pool of blocks: which block belongs to which places, and which are free. An entry whose sequence another entry of the batch starts from does not use a store. `tell` is ignored.

A file whose sequences share one memory returns a third value more: `(whole, step, rows, hold)`. The first two are the words of [`callable_memory`](../../framework/vendor/CALLABLE.md#shared-memory). `rows` is the most rows it takes in one call of `forward`, or `None`. Before the first `forward` of a batch, `serve.py` calls `hold(texts)` with `(sequence, source, keep, length)` for every sequence that the batch changes: it shall start with the first `keep` tokens of `source`, as they were before, and have room for `length`. Zero for both gives it back. The list describes the batch as a whole, so take all of it into account before you hand out memory. `forward` then gets no `moves`. `Blocks.arrange` does this for a file with blocks: it lets sequences share full blocks and returns the pairs of blocks to copy. [pool.py](../check/pool.py) is an example.

A file that shares nothing is offered with room for all sequences at full length. An engine may then give its texts back, and `serve.py` forgets them.

If an entry goes on from a text under another value of a `"compared"` setting, `serve.py` first reads the call before. Then it starts from the longest beginning that any of its sequences has under the right value, and computes the rest, however long that is.

`serve.py` keeps the histories, refuses unlawful entries, splits long ones so that no call has more than `budget` tokens ([`budget`](#settings)), and draws by feeding choices back. `draw` in the configuration is its offer. Drawing saves trips between processes. It still launches every token from Python.

## A model that stays

A model can take minutes to load. To try one worker after the other on the same model, start a host once, and give the workers [relay.py](relay.py) as their `command`:

```bash
python3 callables/process/serve.py callables/vllm/model.py /run/user/1000/model.sock
```

```json
{"command": ["python3", "callables/process/relay.py", "/run/user/1000/model.sock"], "model": "Qwen/Qwen3-0.6B", "dtype": "float32"}
```

The relay hands its line to the host and lives as long as the host works for that worker. The rest of the configuration is as without a host, and the first worker's opens the model. So the first one waits for it, and the later ones don't. When that worker is ready, the model is loaded. If it does not start, its standard error says why. The host's command line is the `command` you would use without it, with the path of the socket added at the end. Relative paths and variables such as `CUDA_VISIBLE_DEVICES` are those of the host.

* **What a later worker finds.** No text of the ones before: histories and stores begin empty. The host asks the model for one token before it says that it is ready. Kernels that were compiled for an earlier worker are there, so only a fresh start shows what a first request costs.
* **What has to be the same.** The three limits, `budget` and all settings of the model. If one differs, the worker does not start, and the relay names it with both values. `draw` and `menu` may change.
* **When a worker ends or is killed,** the host waits for the call it has launched, drops the answers and is free for the next. The relay ends only then.
* **One worker at a time.** The relay of a second one tries for ten seconds and then gives up. So two callables of one worker can't use one host.
* **When the model fails,** at the start or at that one token, the host ends, because memory may be left in a bad state. It does not start again by itself. A worker whose host has gone gives up after [its five starts](#failure).

What a file keeps outside the sequences, such as [torch](../torch/README.md)'s stored states, stays in memory until it is overwritten or the host ends. Who may open the socket gets the model to work for them, so only its owner may. End the host with an interrupt or `SIGTERM`: it removes the socket and exits with 0, though while a model loads it may take a while to notice. A socket left by a host that was killed does not stop the next one. A host outlives the program that started it and keeps the memory of its device. With `stdin` as a third argument, after the path of the socket, it ends when its standard input is closed: the program that starts it holds the other end of a pipe, which closes even if that program is killed.

## Messages

All words are 32-bit in the host's byte order. The socket is the child's standard input. Its standard output goes to the worker's standard error.

| Message | Content |
| --- | --- |
| Open | The three limits, the size of the configuration in bytes, the configuration |
| Step | The mode, the number of words in the batch, the batch |
| Reply | A status, the number of words that follow, the words: the offers, or the answers and a report. None follow a status other than zero, which says that the call raised an error. The offers are the two of `callable_open` and, if the child has them, the one of `callable_begin` and the words of `callable_extras`. If 2 is added to the one of `callable_begin`, the two words of `callable_memory` stand right behind it, and the child has to take texts given back. |

The end of the stream means close. The child answers in the order of the steps. It may be sent more steps before it has answered.

If 4 is added to the offer of `callable_begin`, as `serve.py` does, every reply to a step begins with one more word, which its number of words counts: which step it answers, counted from 0 since the child was started. A reply with an error has that one word. Such a child may answer steps out of turn, but one that uses, copies or gives back a sequence of an earlier step only after that one. An answer to a step that is not open breaks the protocol.

## Work in flight

`process.so` also exports [the functions for work in flight](../../framework/vendor/CALLABLE.md#work-in-flight). It writes each batch to the child without waiting and hands back replies as they arrive, also [out of turn](#what-a-python-file-provides), so the next batch is already there when the child finishes one. `serve.py` remembers its choices and offers tokens that name them. A Python file has nothing to do for this: `forward` sees plain tokens.

If `forward` returns a function, two calls overlap: `serve.py` launches the next batch while the one before is computed, and answers in order. A name becomes `-1` only if it is the whole entry and means the last choice of its own sequence in the call before. For any other name of a choice that is still to come, that call is read first, and so it is if a sequence that it computes is cut back, or copied beyond what it held before. If an entry fails, those that build on it fail too.

Stores and overlap do not go together yet. A batch with `save`, `find` or `keep` waits for the call before it and is finished before the next is taken. A batch that needs several calls, because of `draw` or `budget`, also waits for the one before it, but its own last call may overlap with the next batch.

## Failure

**What has to be done at the end belongs in `atexit`.** The process runs those functions, writes out what was printed, and leaves. It waits for no thread of your file.

If the child ends or closes its line, `process.so` starts it again. The engine only sees a call that takes long.

* **What is kept.** `process.so` keeps the tokens of every sequence and the choices it has told, 8 bytes a token. It adds to them when a call is answered, so the work of a call depends on the tokens fed. A new child knows no sequence. The first entry that goes on with one, or copies it, is sent with `keep` zero and the whole text. Choices already told do not change.
* **What is asked again.** Every call that was out, in order and one at a time. New calls wait until these are done.
* **Who fails.** If the child ends twice with the same call, its entries are given to the new child one by one. The entry with which it ends again is answered with `CALLABLE_FAILED`, and the others get their answers. Entries asked one by one bring no report, and their notes are left out.
* **When it gives up.** After five starts in a row without an answer to any call, where an error is no answer, the callable is lost, as it is after a reply that breaks the protocol, an answer outside the vocabulary, or a new child that offers something else than the first. A start that fails counts.
* **When `forward` raises,** for example because a device runs out of memory, the child lives on. The call is asked again in halves, and their halves, until the entry that raises is alone. That one is answered with `CALLABLE_FAILED`, the others get their answers. Nothing that the child still holds is used after an error: every sequence is sent with its whole text again, and so are the calls that were out. A child that shares its memory is first told to give everything back, since a half may need room that the other half would make. If memory stays short, every call is divided again, which is slow, but each one ends.
* **When everything raises,** the child is asked for one entry with a single token. If it answers, the entries were at fault. If not, the child is replaced and the call asked again. So a bad request that comes again and again costs no start.
* **What is said.** Each start is a line on standard error with the reason, the number of the start and the calls that wait, and so is the reason for giving up.
* **An entry that fails by itself** is a line too: the number of the call, the sequence, where it goes on from, and why, such as a text that was lost or an answer named that nobody asked for. It holds lengths and places and no token. An engine learns only that the entry failed, so look here for the reason when a reply breaks off.

The old child's process group is killed and waited for before the next start, because a process that is left may hold the memory of a device. A process that left the group is not found. Descriptors other than the first three are not inherited.

While a child starts, every request waits, for as long as the model takes to load. A limit on waiting, such as the one of [`deadline`](../../library/engine/deadline), goes on counting and refuses requests meanwhile. A `find` finds nothing in a store that ended with the child.

A child that is alive but silent blocks the call for as long as it lives, unless `pass_seconds` is set in the configuration. It limits each pass, from the message or the end of the pass before. A long prompt that takes many passes is not cut off by it, and loading the model does not count. `serve.py` sets the kernel's alarm, so the process ends even if Python itself stands still. `process.so` then starts it again as after a crash, and [a host](#a-model-that-stays) ends and has to be started again. The alarm is off by default. Choose a minute or more: the first pass of a new kind can compile card programs, and it does so again after each start. If the limit is so short that no pass gets through, the callable is given up after five starts. With a host the worker does not outlive a strike: its five starts find no host, long before a new one has loaded the model. If a card does not let go of a process that was killed, no limit helps. Close gives a child ten seconds and then kills its group. One that is still starting is killed at once.

**What goes into the log.** An error in the model's file is written to stderr with its kind and the places in the code. Its message is left out, since it could quote a client's text. Messages of errors that only speak of memory or of the card are kept, such as a card that is out of memory, and so are all errors before the callable is ready. To look for a fault, begin the `command` with `"env", "CALLABLE_MESSAGES=1"`: then every message is written.
