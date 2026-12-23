# What the connector leaves open

## A component cannot say that it has more to do

`join` passes one letter at each idle turn, and the connector sees only what was said outside. So before it looks at the lines, it takes idle turns until `SILENT` in a row have said nothing, at most `TURNS` after the first. A letter from one half to the other says nothing outside, so one silent turn isn't the end. Rounds without anything to do are repeated 64 times without a pause before `poll` may wait up to 5 ms.

These numbers are guesses about the component. A longer chain of silent letters still waits for the next round, and every round without work pays for its silent turns. An answer such as "call me again" would remove them.

It needs no change to the law. A component may be given any number of idle turns, so the connector can take the answer as a hint that nobody has to prove: a wrong one costs time, never truth. It could be a trait of its own beside `Component`, with one function that says whether something waits. `join` would say whether its queue is empty or a half has more. What stands in the way is that a selected engine is an opaque `Component`: the opener of every package that holds another component would have to pass the answer on, and EVOLVE's statement of the result would have to name the second trait.

## The clock counts whole seconds

A component is told the time in seconds. A policy that waits for a few milliseconds would need more. The unit of `Idle` cannot change: every front writes that number into a reply as `created`, which clients read as seconds, and packages that are merged must stay right without an edit. A finer clock has to be something new beside it. The kernel already gives the nanoseconds, and [`now`](src/lib.rt) drops them.

## A component does not learn of a connection

It first hears of a client with the client's first bytes. A client that says nothing holds one of the 512 places, and only the connector can let it go. It does so when it is told to stop, and when all places are taken and somebody else knocks: then the one who has been silent longest gives way. An event for a new connection would let the component decide.

Until then the connector ignores what a component says to a client it has not heard from, `finish` included, and that client may still speak. `Closed` proves that nothing comes from a closed client for a component that `Serves`, since such a component finishes only clients it has heard. For any other component it could be false.

## A half request in normal service

The connector cannot tell half a request from a whole one that waits for the model: both are open lines to which nothing is said. Only the front knows. It may not close such a client either, since the law lets a component finish only clients that were answered or lost. While finishing, the connector goes by the whole server: no question out, and nothing sent for `STILL` seconds. While others are served that says nothing about one client.

So the front would have to tell the connector of each client whether its request is whole. The connector could then cut those whose first byte came too long ago. The first byte and not the last, since a client can stretch the other by sending a byte at a time. This changes the interface between them, and every front with it. Until then a proxy has to pass on whole requests only.

## Why there are at most 512 connections

`MOST` also bounds how many questions wait inside the engine. Several backs do work at each step for every waiting question, some of them more than in proportion. Raising it wants a back first that looks only at the first few hundred.

## Long settings with many sequences

The settings of a request go to the callable again with every step. Numbers cost next to nothing, even with a full house of a few hundred sequences. Long texts, such as a schema, do: if many requests bring one each, every reply slows down, though none breaks off. This matters once a callable takes such settings on a card with many sequences. Where the time goes then is not known yet. [`channel.h`](../vendor/channel.h) moves the rest of a message after each partial write, which is one suspect. Building, sending and reading the messages are the others. A smaller `request` in the run configuration limits it.

## What is assumed of a callable

`always_served` in `Replying` says that every whole request is closed in the end. It takes an `Endless` run of any component that `Serves`, true answers, a host that gives no descriptor twice, and `Returns`:

> At each moment, for each port `k` and ticket `w`: if a question with ticket `w` waits at `k`, then at some later moment one more answer with that ticket has been told from `k`, or `k` has ended.

That is all it assumes about time. It also takes `Patience`: the model does not fail the same text for ever. That is a fact about the model, so the connector cannot supply it. `replied` turns it into `Replied`, and the law turns that into `Prompt` for a `Plain` and `Ticketed` place. `Returns` holds if the callable hands back each batch it takes or its process dies, and the calls of `take` go on. Neither is proved: the foreign functions promise nothing about their answers.

## From a run of the program to an endless run

`grown` in `Growing` settles every finite run. If a transcript explains the calls up to some moment, then for each earlier moment of the serving loop it has a beginning that explains the calls up to there.

For an endless run this is not enough, and no lemma about the claims can make it so. They say of each moment that some transcript exists, and the transcripts of different moments may have nothing in common. Suppose that a model tells a component a number, and the component speaks after that many idle turns. Take the endless log in which it never speaks. Up to each moment some large enough number explains it. No number explains all of it.

What is missing is a statement about one run, for a loop whose invariant carries the ghost value `w`:

```
(run : Run program) → Starts program (main_call main) (run.state 0) → NeverHalts run → IsFair (λ _. false) run →
  ∥ (time : ℕ → ℕ) × (w : ℕ → W) ×
    ((n : ℕ) → Shows (w n) (calls_at run (time n)) × Step (w n) (w (suc n))) ×
    ((n k : ℕ) → (m : ℕ) × (n ≤ m) × (k + length (calls_at run (time n)) ≤ length (calls_at run (time m)))) ∥₁
```

Here `W` is the state and the transcript of the component, `Shows` is `Kept` between two turns with nothing in hand, and `Step` says that the later transcript extends the earlier one by the component's answers to some events. The last line says that the calls go on, so it needs each `step` and each foreign call to return. `IsFair (λ _. false)` says that no system call blocks for ever. Rattle's `IsCorrect` has only `always`, which speaks of one trace at a time, and `terminates`, which is for programs that end.

The other way is to let the log show the answers, as it would if the worker reached its callables by system calls. The transcript would then follow from the log, if the relation also fixed the order in which clients are visited.

## An endless run of a selected engine

`serve` takes a property of its component. Given `λ c. c ≡ start` it speaks of one component. [The worker](../first/worker) gives it what the selected engine is proved to do, since it must not name the engine's parts, and EVOLVE's function promises that and nothing about which component it returns. So for each moment the claim gives some component that serves, and `grown` gives the same one for every earlier moment. `always_served` takes an endless run of one fixed component, which the claim does not provide. It would, if the function that EVOLVE writes also said that its result is a component with a name of its own.

## The foreign functions

The callables run in processes of their own, and the worker reaches them over sockets. It could do so with the system calls that Rattle already describes, as it does for clients. Then no foreign function would be left, and a run's log would show every answer. `serve` would have to be given the sockets in place of `Models`, and whatever starts the worker would start the callables.
