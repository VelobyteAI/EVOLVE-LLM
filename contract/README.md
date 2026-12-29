# The contract

What this server is proved to keep, and every setting it has. Nothing here says how it's done: that is up to [the library](../library/engine).

| | |
| --- | --- |
| This page | The promise in words, and [what is only measured or wanted](#the-three-maximums) |
| [`promises/conversing`](promises/conversing) | The promise as EVOLVE is asked to prove it. The worker is built for this one unless you say otherwise. |
| [The others in `promises`](promises) | The same for a server [without settings](../framework/first/README.md#an-engine-for-ordinary-clients), for [shared memory](../framework/first/README.md#an-engine-whose-texts-share-memory), for [several callables](../framework/first/README.md#more-than-one-callable) and for [more kinds of request](../framework/first/README.md#an-engine-that-answers-more-kinds-of-request) |
| [`settings.toml`](settings.toml) | Every setting with its value, and the numbers that are built in |

## What the engine promises

An engine is right if **everything it tells a client follows from answers that something in its history justifies**, and if every whole request gets an end. [`rules`](../library/engine/rules) says this once, for any kind of question. A request becomes a rule: it asks questions about the model and says what the client gets for each answer. A new kind of request is a new rule and not a new law.

### Today's chat

[`Always_converses`](../library/engine/conversing) is what [the worker's problem](promises/conversing) asks for:

* **A reply is the model's.** Each token of it is the model's next token after the prompt and the tokens before. The prompt is the one that the model's own template gives for the messages.
* **What was sent is never taken back.** At every moment a client has received a start of its reply.
* **Status 429** only if at least as many others were being served as there are places when the request arrived.
* **Status 500, or an error at the end of a stream,** only if a call failed or the callable was lost.
* **Every whole request gets an end,** if the callable answers every call.
* **Fields that would change the reply and aren't supported** are refused by name.

[The list of fields](../framework/first/README.md#an-engine-for-ordinary-clients) and [checked examples](../library/engine/ordinary/specs/Examples.antt) say how a request is read. The next token is the model's under the settings of the request, such as a temperature, where the callable takes any.

**One thing is assumed beyond that:** a callable that lets the engine send the next call before the last one is answered (`later`) answers only with tokens of the model's vocabulary. [The first steps](../START.md#2-build) say who sees to it. [`Always_welcomes`](../library/engine/welcome), which [`welcoming`](promises/welcoming) asks for, promises the same for chat without settings and doesn't assume this.

## The three maximums

No reply shall stand still for long, and no request shall wait for ever. `settings.toml` says how long is too long. **None of the three is proved as a time.**

| Setting | Proved | Measured | Still only wanted |
| --- | --- | --- | --- |
| `longest_step_ms` | No. How long a device takes can't be proved here. | **The running server times every step** and says on standard error if one takes longer: while it still runs, again each time the longest so far has doubled, and all of them in one line at the end. | Nothing stops a step that takes too long. |
| `standing_still_ms` | In steps, and only for some engines: a running reply gets a token within a fixed number of calls, [if everybody fits](../framework/first/README.md#how-often-a-running-reply-gets-a-token). `serve` prints the number for the engine it starts. It warns if that many steps of `longest_step_ms` take longer than `standing_still_ms`. | By [`measure`](../README.md#measure), at the client, for the load it sends. Not by the running server. | The bound for every engine, and in time |
| `waiting_ms` | No. Every whole request gets an end, but nothing says when. | By `measure`, as above | Any bound at all |

How many steps are allowed isn't a setting. It follows: `standing_still_ms` divided by `longest_step_ms`.

A step is timed from the moment the callable has work until its answer is here, or from the answer before if there was work already. So a callable that is started again in the middle counts as one long step, as it is for the clients.

## What clients may learn of each other

An engine keeps the texts it has computed, and a request that begins like one of them is answered sooner. **So whoever sends a text can tell by the time it takes whether somebody has sent that beginning before.** `texts_speed_up_others` under `[clients]` says whether that may happen between different clients.

| Value | What it means for a client | What it costs |
| --- | --- | --- |
| `true`, unless you say otherwise | Another client's text can make your answer faster, and yours another's. Whoever guesses your text can find out that it was sent. The replies are the same either way. | Nothing in speed |
| `false` | Only an engine starts that promises to keep the texts of different clients apart: [`Keeps_labels`](../library/engine/converses_apart). | A beginning that many clients share, such as the same instructions, is computed anew for each of them. |

* **No engine promises that yet,** so with `false` none starts, and `serve` says why. The build writes the promise down beside the worker if [the problem](promises) asks for it. An engine built for such a problem starts with `false`.
* **A client is whoever sends the same `cache_salt`** with its requests, not a connection: a proxy joins many clients in one connection, and one client can open several. Whoever runs a proxy for others can set the field there. It counts only with a callable that [lists it](../framework/vendor/CALLABLE.md) and an engine that keeps the promise. What happens then to requests without the field isn't settled.
* **`false` won't hide everything.** The load of others still makes everybody wait, and [their lengths can show](../library/engine/apart/README.md). What a callable shares by itself isn't covered either.

`serve` prints the value before the line `ready`.

## The device

What the device computes isn't part of this contract. We call [a step](../framework/vendor/CALLABLE.md): texts go in, chosen tokens come out, whatever the accelerator is. Making only correct calls is our part, and [proved of every back](../library/engine/contract/README.md). That the answers are the model's is the callable's part, and trusted.

## Settings

[`settings.toml`](settings.toml) has all of them, each with a line that says what it does. A [configuration](../configs) is a file of the same form that says only what it changes. A name that `settings.toml` doesn't have is refused, and so is a value of another kind. To see what a server gets in the end:

```bash
framework/tools/settings configs/qwen3-gpu-vllm-small.toml
```

* **Built in:** what stands under `[fixed]` can't be changed by a configuration. `framework/tools/lint` checks that the code still has these numbers.
* **The callable's own:** the table `callable.config` is passed on as it is. What stands there, and what a callable does if a line is missing, is on its page: [process](../callables/process/README.md#settings), [torch](../callables/torch/README.md), [vLLM](../callables/vllm/README.md). A name that a callable doesn't know isn't noticed.
* **Variables of the environment** reach the callable from the shell that starts the server, as for any program. If one matters, write it into `command`, where it can be seen: `["env", "CUDA_VISIBLE_DEVICES=1", "python3", …]`.
* **Which engine is built** isn't a setting of the server. [The build](../framework/first/README.md#build-and-run) takes it, and every engine built for a promise keeps that promise.

## What a part has to prove

An engine is made of a front, which talks to clients, and a back, which talks to the callables. [`contract`](../library/engine/contract/README.md) says what each owes the other. It speaks of any number of callables, trusted or not, and of stores for computed text. A callable's notes and reports claim nothing, so no proof rests on them.

These definitions are fixed. A merged part never has to change because of them: whatever is more general comes with a theorem that carries today's parts over, as [`right_before`](../library/engine/rules/specs/Before.antt) does.

## What is proved of the worker

At every system call, what the worker has done is explained by a run of some component that keeps the promise, with the model's table, the limits and the callable that it was started with. [`Whole`](../framework/first/worker/specs/Lib.antt) states it, and [the worker's page](../framework/first/README.md#what-is-proved) says what it leaves out. In particular, that every client gets an end is proved of the engine and not stated of the running program.

## What is trusted

* The callable: that its answers are the model's. A wrong kernel gives wrong replies, and no proof here notices.
* [The host for callables](../framework/calling/host), in C, and its four functions, whose results the proof takes as arbitrary.
* Rattle's checker and compiler, the linker, libc and the kernel. Each build writes the axioms that its verdict rests on beside it, in `offline.verdict.axioms`.
