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

The two 8s in the [back](back), after `timed_first` and `timed_rest`, are the target in milliseconds. Keep them equal. A call never takes less than the model needs for one token of each running reply, so a target below that only makes the pieces very small. [`timed_cuts`](../../../../library/engine/timed_cuts/package.evolve) lists the values on offer. A larger model needs a larger one.

## What it doesn't do

* It doesn't keep every call within the target. It learns from calls that have ended, so the first ones and those after a sudden change can take longer.
* It doesn't use the time of a call that is larger than every call before it, because the model may still have to compile for that size. [`warming`](../../../../library/engine/warming/package.evolve) leaves that time out. So `smooth` learns a new largest size only from the next call that is no larger. A slow call at a size it has already seen does count, and the pieces get smaller for a while.
* It doesn't make those first calls faster. When you compare engines, put a few requests at the beginning of the load, with a later `at` for all others. `measure` starts the engine afresh each time, and the times of these first requests are in its result too.
* It doesn't make documents faster. With documents and nobody reading beside them, take the default.
* It sends one call at a time.
* A text that comes back is computed again if its sequence has been given to someone else.
