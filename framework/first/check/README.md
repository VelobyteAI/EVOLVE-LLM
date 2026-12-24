# What a new part does to the engine

A part can be proved and still make replies stand still, or let long prompts be read again and again. This check puts one package into an engine, plays seven loads against the built worker, and says in words what it saw.

```sh
framework/first/check/part framework/first/conversing-log NAME...
```

The first argument is the selection to put it into. The engine without the part is built and played first, as the reference. It needs the same environment as [`framework/first/build`](../build). `SERVE_CONFIG` can name another configuration, but only one of a Qwen model: the made-up model finds the questions by the tokens around them.

`NAME` is a package of the library. Its type says where it goes: an order, a rule for giving up stored texts, a guesser, a count or a rule for the next call. An order goes inside `begun_first`, as it would be used. A rule for pieces needs to be told which one it is: `NAME:high:first` or `NAME:high:feed`. The part gets the largest values that its package knows. `NAME:low` takes the smallest.

**Try a part in both engines.** `running_ahead` settles who keeps a sequence before it asks an order, so an order that does harm in `cut_guessing` can look faultless there. A verdict is about a part in one engine.

## What is flagged

1. **A reply that has begun stands still** for more than 20 calls.
2. **Prompts are read again and again:** of 100 tokens read, more than 5 had already been read for the same question.
3. **Not one guess gets through** in the whole play with one client alone, though the engine without the part does get some through.
4. **The worker ends by itself**, or replies break off.

One play can be chance. So a flag needs a fault in the first play and in one of two more.

**Only noted:** replies take clearly more calls, or clearly fewer guesses are right. A small setting may want that. In this model a wrong guess costs nothing, and on a card it does. A new guesser without a single hit is noted, too, because the text may not suit it. A rule around a guesser gets no such excuse.

`try` checks the check: a [count that always answers zero](planted) and `response_ratio` in `cut_guessing` have to be flagged, and today's own rules with their smallest values must not be.

## What it doesn't see

* **Speed.** Every call of the made-up model takes the same time.
* **Whether a part is any good.** "Nothing to remark" only means that it does no harm here. For a rule that gives up stored texts, it doesn't say whether the right ones are kept.
* **Long waits for the first token.** They are normal when more questions are open than there are sequences.
* **Calls that fail,** clients that leave, and more than one callable.
* **Parts for other places,** such as routers, doors and rules for stopping.

## Beside the game

[`guard/play`](../guard/play) plays a back inside a proved program. Its clock is the call, so it says the same every time, and it takes seconds once it is built. Use it first. This check plays the whole worker with its front, its connector and many clients at once, which the game doesn't have, and it knows three loads more: edits, chats, and a mix. Because of the threads, two plays are never quite the same.

It is a tool to run by hand. Nothing starts it. A flag is only said and does not make the command fail. It fails if a part could not be tried or built, or if the engine without the part is flagged itself.
