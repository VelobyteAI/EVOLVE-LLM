# in_steps

**You have an idea about who should go into the next call, and want to try it without writing an engine.** This selection isn't for a load of its own. It's the place to start from.

## What it does differently

The default decides in one part who goes, in which sequence, how much of a prompt is read and what is guessed. Here [ten small passes](../../../../library/engine/passes) do that one after the other, with both floors beneath them. Each can be exchanged, left out or moved, and what the floors promise stays true. [`neighbours`](../../INSTEAD.md#one-step-in-a-row-of-passes) lists the rows one step away.

The passes are taken from the default's rules and have the same numbers. **But places are handed out in another order.** In the default a short question gets a free sequence first, and tokens go by order of arrival. A row has one order for both, and here that is the order of arrival, as the last `ordered_by` says. So a long document that came first can take the last free sequence, and a short question waits longer than in the default.

## What to look at

| `measure` prints | Expect |
| --- | --- |
| `slowest_first`, the longest wait for a first piece of text | either way when there are more clients than sequences: a short question may wait longer, a long document isn't passed over |
| `wall`, the time for the whole load | about the same |

It hasn't been measured. It has only been played in [the guard's game](../../guard/play), where no reply stood still.

## What it doesn't do

* It doesn't reach the default's decisions step by step: apart from the order, a few numbers can differ by a token or two.
* It can't choose which stored text a question starts from, nor when a call starts.
