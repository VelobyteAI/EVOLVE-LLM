# Parts of a serving engine

EVOLVE packages for [the engine's problem](../../framework/first/problem). Each directory is a package. Nothing lists them, and none knows which model is served.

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
| [`pairs`](pairs) | No part of an engine: a proof that a back can batch the questions of two clients |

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

[`back`](back) and [`front`](front) are examples. A value to tune is an argument of the half with a premise of its own, and a statement for each value worth trying, such as `(know window_64 () () ((Window 64)))`. It is never an input of the problem.

A package may hold `package.evolve`, `src/lib.rt`, and `.antt` files under `specs`, `proofs` or `lemmas`. EVOLVE leaves a contribution with any other file for a person to decide.

An engine need not have halves. A package that states `serving.Always_serves` of a component of its own is a candidate too. A pair with letters of its own brings its own package in place of `packing` and `halves`.

## What the first halves do not do

`back` compares the text of every sequence with the question's at each call, and a long reply delays every other client. It never refuses for lack of room, and `front` never closes a client that stops halfway through its request. The contract allows all of this.
