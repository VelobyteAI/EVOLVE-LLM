# smooth

**Replies are being read as they appear, and long documents keep coming in beside them.** There may be more clients than sequences.

## What it does differently

Every engine here has to compute a document before it can answer it. While it does, the replies beside it wait. The default cuts documents into pieces of a fixed size. `smooth` measures how long its calls take and makes the pieces as large as fits into 8 milliseconds. So the pieces suit your card and your model, and shrink when many replies run at once.

Clients beyond the number of sequences wait in a room in front of the engine and go in by order of arrival. The default lets short questions go first, so with more clients than sequences a long document may wait until it is the oldest. Here it isn't passed over.

## What to look at

| `measure` prints | Expect |
| --- | --- |
| `slowest_gap`, the longest pause within a reply | shorter |
| `slowest_first`, the longest wait for a first piece of text | either way: documents go in smaller pieces, but none is passed over for a short question |
| `wall`, the time for the whole load | possibly longer, for the same reason |

## Another target

The two 8s in the [log](log), after `timed_first` and `timed_rest`, are the target in milliseconds. Keep them equal. A call never takes less than the model needs for one token of each running reply, so a target below that only makes the pieces very small. [`timed_cuts`](../../../../library/engine/timed_cuts/package.evolve) lists the values on offer. A larger model needs a larger one.

## What it doesn't do

* It doesn't keep every call within the target. It learns from calls that have ended, so the first ones and those after a sudden change can take longer.
* It doesn't recover at once from a slow start. If the very first calls are slow, for example because the model still compiles, the pieces stay small for some sixty calls and then grow. So send a few requests before you serve or measure. `measure` starts the engine afresh each time, so there they have to stand at the beginning of the load, with a later `at` for all others, and their times count too.
* It doesn't make documents faster. With documents and nobody reading beside them, take the default.
* It sends one call at a time.
* A text that comes back is computed again if its sequence has been given to someone else.
