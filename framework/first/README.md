# The first engine

A whole serving engine made of two components behind the [connector](../connect). It is written to be simple and correct, so that every part has a proved version to start from. [EVOLVE](../../README.md) is meant to replace the parts with faster ones.

```text
clients ── connect ── join ── front ── letters ── back ── connect ── calling ── the callable
```

| Crate | What it decides |
| --- | --- |
| [`talk`](talk) | How requests are read and replies are written. Built from the present worker's sources by [`assemble`](talk/assemble), without its engine or its model. |
| [`site`](site) | How a call is written for the callable and its answer read: tickets, batches, tokens that name answers to come, and what the callable offers |
| [`packing`](packing) | How letters between front and back are laid out, and [what each side promises](packing/specs/Promise.antt) |
| [`front`](front) | What each client is told, and when a question is asked or let go |
| [`back`](back) | Which sequence to resume and what to compute next |
| [`worker`](worker) | Loading the files, opening the callable and joining the parts |
| [`pairs`](pairs) | Nothing in the engine: an example of a back that batches two questions. The build has no need of it. |

## What is proved

`front_meets` says that the front is a `Front` of the present chat contract, and `back_meets` that the back is a `Back` over the callable's words. `split_serves` turns the two into [`engine_serves`](worker/specs/Engine.antt): the joined engine `Serves`. The Rattle code of each part means exactly the component in its theorem. The program's own claim is that at every system call its log is explained by a run of that engine.

The theorem assumes of the model that it takes any history of valid tokens that fits the context (`Takes_every_prompt`), and of the callable that it offers enough sequences and draws (`Enough`). An answer of the wrong shape, or with a token outside the vocabulary, counts as a failure that passes, and the back asks again. That every client gets an end also rests on `Patience`: the model does not let the same text go for ever.

The four functions of the callable's host are axioms. They say only that the functions return.

## Another front or back

[`Engine.antt`](worker/specs/Engine.antt) names what each half has to prove, for a table, a model and the callable's offers:

| Half | Proposition |
| --- | --- |
| Front | `Front_half table m front`, which is `Front (letters m) (house table m) front` |
| Back | `Back_half table m offers back`, which is `Back (letters m) (place offers (house table m)) back`. It may assume `Takes_every_prompt table m` and `Enough most (offers 0)`. |

`halves_serve` turns any two such halves into `Serves`. The code of a half shows that it is the component in its theorem by the `meaning` of `Component`, as `front_open` and `back_open` do.

## What the back does

It keeps the text that each sequence of the callable holds. For the question at the head of the queue it finds the sequence with the longest common prefix. If that sequence holds nothing else, it is extended. If not, its prefix is copied over the next sequence in turn. One call is in flight at a time, and a question is finished before the next begins. It draws as many tokens in a call as the callable offers.

[`Choosing`](back/specs/Choosing.antt) is the only file that knows how a sequence is picked. The other proofs need only that the shared part is no longer than the true common prefix, and that both sequences exist.

## What it does not do

* It answers one question at a time, so a long reply delays every other client.
* It never refuses for lack of room, and it never closes a client that stops halfway through its request. The law allows both.
* It compares the text of every sequence with the question's at each call.

## Build and run

`framework/first/build` proves and links the crates named, in order. `BUILT` names directories with crates that are already built.

```bash
SERVE_CONFIG=configs/qwen3-cpu.json framework/first/build law reply talk site packing component joint connect calling front back worker
```

It needs the same inputs as [the present worker's build](../tools/check-engine). The result has the same files as the present worker's, so `serve` and `measure` run it.
