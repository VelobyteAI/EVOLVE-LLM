# What the engine promises

An engine is right if **everything it tells a client follows from answers that something in its history justifies**, and if every whole request gets an end. [`rules`](library/engine/rules) says this once, for any kind of question. A request becomes a rule: it asks questions about the model and says what the client gets for each answer. A new kind of request is a new rule and not a new law.

## Today's chat

[`Always_converses`](library/engine/conversing) is what [the worker's problem](framework/first/conversing) asks for:

* **A reply is the model's.** Each token of it is the model's next token after the prompt and the tokens before. The prompt is the one that the model's own template gives for the messages.
* **What was sent is never taken back.** At every moment a client has received a start of its reply.
* **Status 429** only if at least as many others were being served as there are places when the request arrived.
* **Status 500, or an error at the end of a stream,** only if a call failed or the callable was lost.
* **Every whole request gets an end,** if the callable answers every call.
* **Fields that would change the reply and aren't supported** are refused by name.

[The list of fields](framework/first/README.md#an-engine-for-ordinary-clients) and [checked examples](library/engine/ordinary/specs/Examples.antt) say how a request is read. The next token is the model's under the settings of the request, such as a temperature, where the callable takes any.

**One thing is assumed beyond that:** a callable that lets the engine send the next call before the last one is answered (`later`) answers only with tokens of the model's vocabulary. [The first steps](START.md#2-build) say who sees to it. [`Always_welcomes`](library/engine/welcome), which [`welcoming`](framework/first/welcoming) asks for, promises the same for chat without settings and doesn't assume this.

## What a part has to prove

An engine is made of a front, which talks to clients, and a back, which talks to the callables. [`contract`](library/engine/contract/README.md) says what each owes the other. It speaks of any number of callables, trusted or not, and of stores for computed text. A callable's notes and reports claim nothing, so no proof rests on them.

These definitions are fixed. A merged part never has to change because of them: whatever is more general comes with a theorem that carries today's parts over, as [`right_before`](library/engine/rules/specs/Before.antt) does.

## What is proved of the worker

At every system call, what the worker has done is explained by a run of some component that keeps the promise, with the model's table, the limits and the callable that it was started with. [`Whole`](framework/first/worker/specs/Lib.antt) states it, and [the worker's page](framework/first/README.md#what-is-proved) says what it leaves out. In particular, that every client gets an end is proved of the engine and not stated of the running program.

## What is trusted

* The callable: that its answers are the model's. A wrong kernel gives wrong replies, and no proof here notices.
* [The host for callables](framework/calling/host), in C, and its four functions, whose results the proof takes as arbitrary.
* Rattle's checker and compiler, the linker, libc and the kernel. Each build writes the axioms that its verdict rests on beside it, in `offline.verdict.axioms`.
