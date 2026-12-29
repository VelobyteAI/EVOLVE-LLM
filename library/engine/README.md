# Parts of a serving engine

EVOLVE packages for [the engine's problems](../../framework/first/README.md). Each directory is a package. Nothing lists them, and none knows which model is served.

| Package | Says |
| --- | --- |
| [`law`](law) | What serving is, for any engine. [What it leaves open](law/OPEN.md). |
| [`component`](component), [`joint`](joint) | What a component is, and how two become one |
| [`strings`](strings), [`http`](http), [`json`](json), [`tokens`](tokens), [`chat`](chat), [`response`](response), [`reply`](reply) | How requests are read, turned into tokens and back, and how replies are written |
| [`talk`](talk) | What is asked and told for one request, given a [`Dialect`](talk/src/dialect.rt): the model's table, template and limits |
| [`site`](site) | How a call is written for the callable and its answer read: tickets, batches, tokens that name answers to come, and what the callable offers |
| [`serving`](serving) | The contract. What an engine is given, and when a component `Serves`. |
| [`halves`](halves) | An engine can be made of a front, which talks to clients, and a back, which talks to the callable. If one is among the `Fronts` and the other among the `Backs`, their join `Serves`. |
| [`packing`](packing) | The letters that such a front and back exchange, and what each side promises of them |
| [`front`](front) | A front. It asks one question for each client and tells the client the answer as it arrives. |
| [`back`](back) | A back. It resumes the sequence with the longest common prefix, answers one question at a time, and draws as many tokens in a call as the callable offers. |
| [`batched`](batched) | A back that answers up to as many questions in a call as there are sequences. |
| [`pairs`](pairs) | No part of an engine: a proof that a back can batch the questions of two clients |
| [`ordinary`](ordinary) | How a request from an ordinary OpenAI client is read, with [examples](ordinary/specs/Examples.antt) that are checked |
| [`json_level`](json_level), [`tooled_json`](tooled_json) | How messages and tools are read from a request's JSON, for prompts with [tools](tooled). No engine uses them yet. Text parts are joined as in `ordinary`; the rule stands in both packages. |
| [`porter`](porter), [`welcome`](welcome) | A reader before any front. It passes a plain request on, and answers `/v1/models`, `/health` and refused fields itself. |
| [`rules`](rules) | What an engine owes a client, for any kind of question. Every engine for today's contract meets it. |
| [`conversing`](conversing) | What a client of a chat with settings is promised. No front meets it yet. |
| [`narrowed`](narrowed) | Today's `Room`, made from the ground of [the wider contract](contract/README.md) |

Halves that EVOLVE merged since are not in this table. [`parts` shows](../../framework/first/README.md#choose-an-engine) where each of them fits.

* To add only a policy, start from [`scoring`](scoring), [`advised`](advised) and [`ranked`](ranked): a back that takes any advice, and one that orders questions and gives up texts by two scores. A policy says in a `know` that it fits. Give it variables and premises if it works with every setting, or with every other part, that meets the premises: `parts` then offers all of them. A `know` without variables is one finished choice, such as `(know waits_16 () () ((Waiting 16)))` for a value to try.
* [`refusing`](refusing) is a front that can refuse a request with status 429. A rule such as [`waiting_limit`](waiting_limit) decides when. Its term `gated` takes the front as an argument, but `gated_does` covers `front.front` only. [`gates`](gates) covers the front of `conversing`. For another front the promise needs a statement of its own, or a proof that this front is equal to `front.front`.
* [`expiring`](expiring) refuses a request that has waited too long. A rule such as [`deadline`](deadline) names the request, and the gate ignores a choice that the contract doesn't allow. `expiring_does` covers `front.front`, and [`gates`](gates) covers the front of `conversing`. Only one of the two gates can stand before a front: [`gates` says why](gates/README.md).
* [`prompt_memory`](prompt_memory) keeps the tokens of earlier turns. [`remembering`](remembering) is `front` with this memory. `front_remembers` says that the two are equal, so a rewrite can put it where a proof names `front.front`, as in `gated`. If clients share one memory, a client can tell from the time of a reply that someone sent the same text before, as with stored prefixes.

[Mechanisms to pick from](MECHANISMS.md) lists what vLLM and SGLang do, and which of it a package can do here today.

A wider contract, with several ports, stores, settings and checked guesses, is stated in [`contract`](contract/README.md). It stands beside this one, and no package here has to change.

## Add a half

Add a directory `NAME` with a `package.evolve`, an implementation and its proof. A back declares three things:

```
(package NAME
  (use component halves packing serving)
  (mean NAME () (fn serving.Room (component.Component (component.Either serving.Handle packing.Channel))))
  (know NAME_does ((dialect serving.Dialect) (room serving.Room)) ((serving.Told dialect room)) ((halves.Always_backs dialect room (NAME room))))
  (impl NAME_open ((room serving.Room)) ((serving.Usable room)) (NAME room) (component.Component (component.Either serving.Handle packing.Channel)) total))
```

`use` names every package that the specifications or the code mention. [`Always_backs`](halves/specs/Lib.antt) means `Backs dialect m offers back` for every model `m` and every `offers`, where the back may assume `Takes_every_prompt dialect m` and `Enough dialect room.draws (offers 0)`. A `Room` is what the host tells a back: the model's limits, how many sequences there are and how many tokens the callable draws in a call. A front is given the `Dialect`, and `Always_fronts` means `Fronts dialect m front` for every `m`:

```
(package NAME
  (use component halves packing serving)
  (mean NAME () (fn serving.Dialect (component.Component (component.Either serving.Client packing.Channel))))
  (know NAME_does ((dialect serving.Dialect)) () ((halves.Always_fronts dialect (NAME dialect))))
  (impl NAME_open ((dialect serving.Dialect)) ((serving.Sound dialect)) (NAME dialect) (component.Component (component.Either serving.Client packing.Channel)) total))
```

[`back`](back) and [`front`](front) are examples. A value to tune is an argument of the half with a premise of its own, with [a range and a few single values](../../CONTRIBUTING.md#let-a-search-vary-it). It is never an input of the problem.

### Say what it does

An agent that searches for an engine sees the name of a part and what its README.md says of it. So a part that a search can offer has a paragraph there, in at most 420 characters, that begins with its name in backquotes, as in [`first_come`](first_come/README.md). There are two kinds, with two owners:

* **The part says what it computes** from what it is given: which numbers matter and which way, how it differs from its nearest relative, what it costs. It says nothing about what an engine does with the answer, since that differs from engine to engine.
* **An engine says what is decided at its places,** in a paragraph that begins with `PART.PARAMETER`, as in [`rests_in_order`](rests_in_order/README.md#its-places): when it asks, whom the answer is about, and what the given things mean there. A wait can start again at every place that is given or run from the arrival, and a time that nobody reports stays unknown.

A part with more numbers than fit into its paragraph describes each in one of its own, `PART.NUMBER`, as in [`ema_quad_mind`](ema_quad_mind/README.md#its-numbers): in which unit it is, what a higher value does, and when it does nothing. A search shows it beside the number. Read it off the code, not off the name.

`framework/tools/described NAME` shows both, or says what is missing: the part's own, a number that it doesn't explain, or a name that isn't the package's. Leave out arguments such as `room` that aren't chosen. Whether a text is true, only a reader can tell. After the part's own words it adds the numbers that the library lists first for it, so the page needn't repeat them. `try` refuses a branch only for what is missing on the pages of the packages that it touches. A part whose page is missing or leaves something open is no hindrance to others, but no search offers it by itself. The choosers `picked_...` need no page: they all do the same, and `described` says it for them.

A package may hold `package.evolve`, `src/lib.rt`, and `.antt` files under `specs`, `proofs` or `lemmas`. EVOLVE leaves a contribution with any other file for a person to decide, a README.md too.

An engine need not have halves. A package that states `serving.Always_serves` of a component of its own is a candidate too. A pair with letters of its own brings its own package in place of `packing` and `halves`.

## What the first halves do not do

The contract allows all of this, so a proof does not show it:

* Neither `front` nor a back refuses for lack of room. Every question waits its turn. [`refusing`](refusing) does refuse.
* `front` never closes a client that stops halfway through its request.
* `back` answers one question at a time, so a long reply delays every other client.
* `batched` lets a question keep its sequence until it is answered. When every sequence is taken, a short question waits until one of the running ones ends.
* `batched` starts no call before the last one is answered, so a question that arrives waits for the longest draw in the batch.
* A call that fails as a whole ends every question in it with an error.
* For each question in a call, both compare the text of every sequence with the question's. `batched` does so for every running question, so its time in each call grows with the square of the number of sequences and with the length of the shared text.
* Two running questions with the same text make `batched` move sequences about. It gives one of them another sequence, which can be one that a third question holds, and then copies that question's text as well.
