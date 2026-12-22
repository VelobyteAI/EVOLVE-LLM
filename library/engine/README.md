# Parts of a serving engine

EVOLVE packages for [the engine's problem](../../framework/first/problem). Each directory is a package. Nothing lists them, and none knows which model is served.

| Package | Says |
| --- | --- |
| [`law`](law) | What serving is, for any engine. [What it leaves open](law/OPEN.md). |
| [`component`](component), [`joint`](joint) | What a component is, and how two become one |
| [`strings`](strings), [`http`](http), [`json`](json), [`tokens`](tokens), [`chat`](chat), [`response`](response), [`reply`](reply) | How requests are read, turned into tokens and back, and how replies are written |
| [`talk`](talk) | What is asked and told for one request, given a [`Dialect`](talk/src/dialect.rt): the model's table, template and limits |
| [`serving`](serving) | The contract. What an engine is given, what a message to the callable means, and when a component `Serves`. |
| [`halves`](halves) | An engine can be made of a front, which talks to clients, and a back, which talks to the callable. If one is among the `Fronts` and the other among the `Backs`, their join `Serves`. |
| [`packing`](packing) | The letters that such a front and back exchange, and what each side promises of them |
| [`front`](front) | A front. It asks one question for each client and tells the client the answer as it arrives. |
| [`back`](back) | A back. It resumes the sequence with the longest common prefix, answers one question at a time, and draws as many tokens in a call as the callable offers. |

## Add a half

Add a directory `NAME` with a `package.evolve`, an implementation and its proof. A back declares three things:

```
(package NAME
  (use component halves packing serving)
  (mean NAME () (fn serving.Room (component.Component (component.Either serving.Handle packing.Channel))))
  (know NAME_does ((dialect serving.Dialect) (room serving.Room)) ((serving.Suits dialect room)) ((halves.Backs dialect (NAME room))))
  (impl NAME_open ((room serving.Room)) ((serving.Usable room)) (NAME room) (component.Component (component.Either serving.Handle packing.Channel)) total))
```

`use` names every package that the specifications or the code mention. A `Room` is what the host tells a back: the model's limits, how many sequences there are and how many tokens the callable draws in a call. A front is given the `Dialect`:

```
(package NAME
  (use component halves packing serving)
  (mean NAME () (fn serving.Dialect (component.Component (component.Either serving.Client packing.Channel))))
  (know NAME_does ((dialect serving.Dialect)) () ((halves.Fronts dialect (NAME dialect))))
  (impl NAME_open ((dialect serving.Dialect)) ((serving.Sound dialect)) (NAME dialect) (component.Component (component.Either serving.Client packing.Channel)) total))
```

[`back`](back) and [`front`](front) are examples. A value to tune is an argument of the half with a premise of its own, and a statement for each value worth trying, such as `(know window_64 () () ((Window 64)))`. It is never an input of the problem.

An engine need not have halves. A package that states `serving.Serves` of a component of its own is a candidate too. A pair with letters of its own brings its own package in place of `packing` and `halves`.

## What the first halves do not do

`back` compares the text of every sequence with the question's at each call, and a long reply delays every other client. It never refuses for lack of room, and `front` never closes a client that stops halfway through its request. The contract allows all of this.
