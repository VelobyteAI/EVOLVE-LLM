# gated

**An open service: anybody can come, and at times many more ask than the model can answer.**

**Not for a batch, unless you raise the limit.** Here 64 requests may wait, and the next one is refused at once. A program that sends hundreds together, as some benchmarks do, loses those that are refused. Raise `waiting_limit.most` for it, at the start and without building again: [how](#how-many-may-wait).

## What it does differently

[`answering`](../../answering) never refuses. Whoever comes waits, however many wait already, and in a rush everybody waits longer and longer.

Here only so many may wait. Whoever comes when that many wait is refused at once and can go elsewhere or try again later. Everything else is as in `answering`, whose front and back it takes as they are.

**It counts who waits and not how much they ask for.** Short questions and long documents are the same to it.

**Those let in wait their turn, and no time is promised.** Fewer stand before them than without a limit, but how long each takes depends on your load.

## What a refused client gets

Status 429 with a page in JSON: `too many requests`, of type `rate_limit_error`. Nothing of a reply has been sent by then. It's proved that nobody gets this unless at least `capacity` others were being served when they asked, those who wait included.

* **With OpenAI's client for Python a refusal mostly reaches the user.** It tries again by itself, but only twice and within some 1.5 seconds, and a rush usually lasts longer. Then the program gets a `RateLimitError`. Whoever wants more tries sets that in the client: `OpenAI(max_retries=5)`.
* **vLLM and SGLang send 503 instead** if you set a limit there; by default neither has one. A program or a load balancer that looks for 503 has to learn 429.
* **There is no `Retry-After`,** so nobody is told when to come back.

## How many may wait

**Places times the wait you accept, divided by the time a reply takes.** With 16 places (`capacity`), replies of about 10 seconds and 40 seconds of patience, that's 64. Take it as a start and look at your own load.

* **Too low,** and people are refused in a short rush that would have been over in a moment.
* **Too high,** and it's `answering` again.
* **0** refuses everybody who doesn't find a free place.

To change it without building again, build once with open numbers:

```bash
mkdir "$WORK/gated"
PROBLEM=opened SELECTION=framework/first/selections/gated RUN_RESULTS_DIR=$WORK/gated framework/first/build
```

Put all numbers of `$WORK/gated/opened/today.json` under `numbers` in the configuration and change `waiting_limit.most`. [More on this](../../README.md#numbers-handed-over-at-the-start).

## Before another back

The gate stands around the front, so it goes with another back for `answering` too, such as one with a store. Copy both files into a folder of your own, with `problem`, and give that folder as `SELECTION`:

```bash
mkdir "$WORK/mine"
cp framework/first/selections/gated/{front,problem} THE_OTHER_SELECTION/back "$WORK/mine"
```

## What to look at

**A refused request is a lost one.** An engine that refuses half the load looks fast, because the rest is served sooner. So compare engines only on a load where nobody is refused, or count every refusal as a failure.

`measure` does that by itself: it stops with an error at the first refused request. With `--refusals` it goes on, and all its times are then over the answered only.

| `measure --refusals` prints | Expect |
| --- | --- |
| `refused`, how many of how many got status 429 | none as long as fewer wait than may |
| `slowest_first`, the longest wait for a first token among those who were answered | shorter than with `answering` in a rush |

It has been tried with a made-up model, not yet with a real one. With many more clients at once than places, the last one let in had its reply after about a quarter of the time that the last one waits without a limit.

## What it doesn't do

* It doesn't look at how long a prompt is or how long a reply may get.
* It turns nobody away who is waiting already, however long that takes.
* It doesn't tell clients apart. One who sends many requests takes the places of others.
