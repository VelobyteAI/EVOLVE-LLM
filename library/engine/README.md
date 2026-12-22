# Parts of a serving engine

EVOLVE packages for [the engine's problem](../../framework/first/problem). Each directory is a package, and no list names them.

| Package | Says |
| --- | --- |
| [`serving`](serving) | The contract. What an engine is given, what a message to the callable means, and when a component `Serves`. |
| [`halves`](halves) | An engine can be made of a front, which talks to clients, and a back, which talks to the callable. If one is among the `Fronts` and the other among the `Backs`, their join `Serves`. |
| [`packing`](packing) | The letters that such a front and back exchange, and what each side promises of them |
| [`front`](front) | A front. It asks one question for each client and tells the client the answer as it arrives. |
| [`back`](back) | A back. It resumes the sequence with the longest common prefix, answers one question at a time, and draws as many tokens in a call as the callable offers. |
| [`lone`](lone) | A back with one sequence that asks for one token at a time. It is `back` with other settings and rests on its proof. |

## Add a half

Add a directory `NAME` with a `package.evolve`, an implementation and its proof. A back declares three things, and a front does the same with `Fronts`:

```
(mean NAME () (fn Nat (component.Component (component.Either serving.Handle packing.Channel))))
(know NAME_does ((t serving.Table) (most Nat)) ((serving.Offered most)) ((halves.Backs t (NAME most))))
(impl NAME_open ((most Nat)) () (NAME most) (component.Component (component.Either serving.Handle packing.Channel)) total)
```

`serving.Offered most` lets EVOLVE find the number that the callable offers. A half that does not need it leaves it out.

Then `framework/first/build admit NAME` proves the package, and `candidates` lists the engines it makes with every half that is already there. Nothing else has to change.

An engine need not have halves. A package that states `serving.Serves` of a component of its own is a candidate too. A pair with letters of its own brings its own package in place of `packing` and `halves`.

## What the first halves do not do

`back` compares the text of every sequence with the question's at each call, and a long reply delays every other client. It never refuses for lack of room, and a client that stops halfway through its request is never closed. The contract allows all of this.
