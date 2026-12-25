# gated

**Anybody can come: an open service, where at times many more ask than the model can answer.**

## What it does differently

The default never refuses. Whoever comes waits, however many wait already, and in a rush everybody waits longer and longer.

Here only so many may wait, 16 as it stands. Whoever comes when that many wait is refused at once and can go elsewhere or try again later.

**It counts who waits and not how much they ask for.** Sixteen short questions and sixteen long documents are the same to it.

Everything else is as in [`answering`](../../answering): tools, schemas, completions and the rest. [`refusing`](../../../../library/engine/refusing) is the gate, and [`gates_by`](../../../../library/engine/gates_by) proves that it may stand there.

## What a refused client gets

Status 429 with a page in JSON: `too many requests`, of type `rate_limit_error`. Nothing of a reply has been sent by then. Many programs then try again by themselves, as OpenAI's for Python does. The page doesn't say when: there is no `Retry-After`.

It's proved that nobody gets this unless at least `capacity` others were being served when they asked, those who wait included.

## How many may wait

**Places times the wait you accept, divided by the time a reply takes.** With 16 places (`capacity`), replies of about 10 seconds and 20 seconds of patience, that's 32. Take it as a start and look at your own load.

* **Too low,** and people are refused in a short rush that would have been over in a moment.
* **Too high,** and it's the default again.
* **0** refuses everybody who doesn't find a free place.

It can be a number at the start, so that no engine has to be built for another one:

```bash
mkdir "$WORK/gated"
PROBLEM=opened SELECTION=framework/first/selections/gated/log RUN_RESULTS_DIR=$WORK/gated framework/first/build
```

Put all numbers of `$WORK/gated/opened/today.json` under `numbers` in the configuration and change `waiting_limit.most`. [More on this](../../README.md#numbers-handed-over-at-the-start).

## What to look at

Give `measure` the switch `--refusals`. Without it, it stops at the first refused request.

| `measure` prints | Expect |
| --- | --- |
| `refused`, how many of how many got status 429 | none as long as fewer wait than may |
| `slowest_first`, the longest wait for a first token among those who were answered | shorter than with the default in a rush |

All its times are then over the answered only. **So don't compare them with those of another engine without looking at `refused`:** an engine that refuses half the load looks fast.

## What it doesn't do

* It doesn't look at how long a prompt is or how long a reply may get.
* It turns nobody away who is waiting already, however long that takes.
* It doesn't tell clients apart. One who sends many requests takes the places of others.
