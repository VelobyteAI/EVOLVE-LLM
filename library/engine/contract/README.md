# The contract for an engine's parts

An engine is a front, which talks to clients, and a back, which talks to ports. A **port** computes: it is a callable on this machine or on another one. Both boundaries carry the same thing:

* a **text**, with its **settings**. The answer is a claim about that text under those settings, and the proof is about it.
* **notes**, which are any words at all. They claim nothing. A receiver may ignore them, so no proof depends on them.

What vLLM and SGLang have parts for is then a policy of a package: which port to ask, what to ask ahead or guess, what to keep where, whom to serve first.

## What to prove

| For | Prove | From |
| --- | --- | --- |
| a back | `contract.Always_backs_within dialect ground back` | `contract.Told dialect ground` |
| a front | [`hosting.Always_hosts`](../hosting/README.md) | see there |
| a whole engine | [`conversing.Always_converses`](../conversing/README.md) | see there |

`hosting.halves_converse` joins such a front and such a back. It is proved.

A back that never names a token still to come can prove the stronger `contract.Always_backs`. It is then one for `Always_backs_within` too, and today `spread` takes it for several ports.

Don't build on `contract.Always_serves`, `contract.Always_serves_within` and `contract.Always_fronts`. They are older ways of saying the same for plain chat, and are meant to go.

## What a part is told

[`Ground`](src/lib.rt) replaces `Room`. It holds the model's limits, the longest settings, the number of clients and the ports. Each `Port` says whether it is trusted, how many sequences it has (`seats`), how many tokens it draws, its modes, whether a token may name an answer still to come (`later`), and its stores. `Ground`, `Port` and `Store` can be cloned.

* Every trusted port computes the same model, so a claim from any of them counts. A port that isn't trusted can be a drafter.
* Port `k` of the list is `Handle` `k`. A port can be lost at any time and doesn't come back. A back may say that nothing can be answered only when every trusted port is lost.
* A **store** keeps computed texts and gives them back: host memory, a disk, another machine. It has a name, a number of places, and may outlast the process (`lasting`). Two ports that list the same name share the store.

## What a part can ask of a port

A message is `Calls`: a list of `Query`, each an entry as before with two more fields.

| Field | Meaning |
| --- | --- |
| `want` | How many answers to read, for the last `want` positions. With guesses fed as input, that checks them all in one call. With `want` and `draw` zero, the port computes the text and tells nothing but that it has. |
| `settings` | What the answer depends on besides the text: temperature, seed, adapter, grammar. The claim names them. |

After the queries come the notes. [`notes`](../notes/specs/Lib.antt) has four:

| Note | Asks the port to |
| --- | --- |
| `save a b` | copy what is at `a` to `b`, before the queries. `a` may be one of the port's own sequences (store 0), `b` may not. |
| `find q s` | look at `s` for a start of query `q`'s text, after the saves |
| `keep q s` | leave query `q`'s text at `s` when it is done, drawn tokens included |
| `tell` | add a report |

A message may hold several `find` notes for one query: the longest text that agrees wins. `save` notes are carried out in the order written, all before the queries. No proof depends on either.

A port may let a `save` from one store to another go on beside the call and after it, because no query's state depends on it. Then two things must hold. Until the copy is done, a `find` on its target waits or finds nothing. And a later `save` that reads or writes one of its two places waits for it, unless both only read. A back can use this to bring a text from a slow store to a fast one while its question still waits. A `save` from the port's own sequences isn't covered: the queries of the same message may overwrite what it copies.

A report is the words that follow the tokens of an answer. Today's reading of an answer already ignores them. [`notes`](../notes/specs/Lib.antt) has four facts:

| Fact | Its words | It says |
| --- | --- | --- |
| `room` | 1, store, places | how many places of the store are empty. For store 0, how many of the port's own sequences. A place is always a whole text, never a block of memory |
| `holds` | 2, store, place, tokens | how many tokens of its text the place holds |
| `took` | 3, microseconds | how long the call took |
| `free` | 4, store, tokens | how many more tokens the store can take without giving up a text it was asked to hold. Store 0 is the memory of the port's own sequences. A port that counts in blocks gives the free blocks times the tokens in a block |

A reader ignores a report from the first kind it doesn't know. Facts claim nothing: they may be out of date when they are read, so no proof depends on them, and a call that runs out of memory all the same fails like any other.

**A kept text is never trusted by its place.** The port knows the whole text of a query, since it knows the text of its own sequences. It compares the tokens, the settings that change the state, and the model with what it finds, reuses the part that agrees if that is longer than what the query keeps, and computes the rest. So a place may be reused, overwritten, empty or written by another machine or an earlier run, and no claim becomes false. A port that can't do it now lets the query pass, as today, and may not do so for ever.

No note writes to a sequence, so a note never changes what a query means, whatever the query starts from. A port may ignore any of them.

That the bytes in a store are what was put there is part of trusting the port that reads them.

## On the wire

`ticket, mode, answers wanted`, then for each query `sequence, source, keep, count, draw, want` and its tokens. If any query has settings or there are notes, the word 4294967295 follows, then for each query the length of its settings and the settings, then the notes. Without that word the message is today's. A callable that knows neither settings nor notes gets a ground with `settings` zero and no stores.

A question from front to back is a number, a budget and the text, as today. If its first word is 4294967295, then the length of the settings, the settings, the length of the notes, the notes and the text follow.

## Naming an answer still to come

A call must be legal whatever the answer it names turns out to be. Models are quantified without a bound on `next`, so no back can name such an answer for every model. [`Always_backs_within`](specs/Within.antt) adds the premise that a model of a ground that has a port with `later` answers below the vocabulary. Without such a port the premise is empty. [`Always_converses`](../conversing/README.md) takes the same premise, so an engine for it may name answers to come. `Always_serves`, `Always_right` and `Always_welcomes` don't, so theirs may not. Every back for `Always_backs` is one for this statement (`backs_within`), and `halves_within` joins it with any front of `Always_fronts`.

The premise is a promise of the callable that offers `later`. Nobody else can keep it: the model computes with the answer before anyone has read it.

## Refusing a request that waits

A status 429 may come long after the request did. The promise asks for an explanation of each trace by itself, so a front needn't decide on arrival. Three things must hold when it refuses:

* The house was full when the request arrived: at least as many others were being served as there are seats.
* None of the others counted for that has been refused by then. So a front has to remember who filled the house for whom, and may not refuse both.
* Nothing has been sent to the client. After the first bytes of a reply the 429 is no longer possible.

A front that has already asked its back releases the question. A request that found a free seat has to be answered, however long it waits. [`expiring`](../expiring/src/lib.rt) does this around [`front`](../front/src/lib.rt): a `Patience` says who gives up, and the proof holds for every `Patience`. [`deadline`](../deadline/src/lib.rt) is one, which gives up after a set number of seconds. `is_told` in [`refusing`](../refusing/specs/Refusing.antt) proves the step that sends the 429, after any trace in which the request is marked as refused.

## Firm and not

| Definition | State |
| --- | --- |
| `Always_backs` | firm |
| `Always_backs_within` | firm. Use it for new backs. A proof of the line above is one of this. |
| `Always_fronts`, `Always_serves`, `Always_serves_within`, `halves_serve`, `halves_within` | meant to go. Build nothing new on them. |
| `Calls`, `Query`, the wire above | firm |
| `letters`: a text with settings and notes | firm |
| `Trusted`, `Offered`, `Fits_port`, `place` | firm |
| `Ground`, `Port`, `Store` | firm, but fields may be added. Read the fields you need and never build one. |
| `Told`, `Narrowed` | firm, with no new fields: packages prove them, and a new field would leave such a proof incomplete |
| `notes`: the words of notes and reports | firm. More kinds may be added; a port ignores the notes from the first kind it doesn't know, and a reader does the same with a report. |
| How a client asks for settings | defined in [`conversing`](../conversing/README.md#settings): the callable declares them in a menu. The older promises, such as `Always_serves`, know no settings. |
| How a client asks for priority or a session | not defined yet. A [reader](../conversing/README.md#the-reader) for `conversing` can turn a field of a request into notes. |
| The meaning of settings | open. To a proof they are words that the model's `next` depends on. |

A new field in `Ground`, `Port` or `Store` leaves a merged package proved if the package only reads the others, and if no frozen definition starts to use the new field. No merged package builds one of the three; the host does, in its [worker](../../../framework/first/worker/src/main.rt), and changes with them. That was found by searching and isn't proved, so whoever adds a field proves every package that uses `contract` again in one run.

Proved: a message has only one reading (`one_call`), and an engine for today's contract meets this one where only the first port is trusted and has a sequence for every client (`engine_before`). The host makes its room from the ground with [`narrow_room`](src/lib.rt). So every engine that today's halves make is one here.

Today's fronts can be joined with backs written for this contract: `mixed_serve` in [`mixed`](../mixed) proves it.

[`conversing`](../../../contract/promises/conversing) asks EVOLVE for an engine where only the first port is trusted, and [`spreading`](../../../contract/promises/spreading) for one with any number of trusted ports.

## What it opens

Of the 66 host-side mechanisms that need something first, 37 could be written as packages.

| Idea | Mechanisms | Count |
| --- | --- | --- |
| Several ports | scheduling ahead, more steps in flight, routing, equal engines, engines for long and short requests, losing engines and taking up spare ones | 6 |
| Several answers | guesses from earlier text, trees as entries that share a source; with a second port, a draft model beside the large one or on its own machine | 4 |
| Stores | tiers in host memory, on disk and elsewhere, keeping what the device gives up, loading while waiting or computing, joining loads, recomputing what failed, compression without loss | 8 |
| Stores shared by ports | prefill and decoding apart (fetched or sent), reading another engine's state, leases, changing roles, short prefills on the decoder | 6 |
| Settings | sampling, grammars, scores for allowed tokens only, custom scores, watermarks, adapters. The callable carries them out. | 6 |
| Reports | admission by free memory, telling what is cached and how busy a port is | 2 |
| Notes on a question | caches apart for each client, sessions, hints on what to keep, priorities, predicted lengths | 5 |

The last five also wait for a front that writes such notes. Settings no longer wait for a wider `Dialect`: [`conversing`](../conversing/README.md#settings) takes them.

29 stay out:

| Mechanism | Why | What would open it |
| --- | --- | --- |
| Reusing text at another position, cutting old turns | They change answers | Nothing, unless named as another model |
| Rejection sampling, relaxed acceptance | The law doesn't say how often a token comes, or which are good enough | A law about distributions |
| Compiling grammars, filling masks in parallel, jumping over forced text, limits on thinking | A package can't know what a grammar allows. Filling in parallel also needs threads. | A meaning for grammars in the contract |
| Log-probabilities, beam search, embeddings and rewards as results, hidden states | An answer is a token | Answers of other kinds |
| Images, embeddings as prompts, an engine for images | A text is a list of tokens | A symbol that names stored content |
| Tool-call parsers, several replies, requests in parts | They change the client's format | A wider `Dialect` |
| Block diffusion | A token depends on later ones | Another law |
| Nine changes to the host: sleeping, draining, processes, threads, shared memory, snapshots, sleep and wake, new weights, new code | They belong to the connector or the operator | Not a package |
| Attention and feed-forward apart | Inside the model's computation | Out of scope |
