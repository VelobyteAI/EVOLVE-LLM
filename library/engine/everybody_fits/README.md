# `everybody_fits`

**What it doesn't say:** nothing about memory, and nothing about time. It only counts what one call may carry in words.

**What it is:** the condition that every sequence can send its longest entry in the same call:

> sequences × the greater of (context + 6) and (words of settings + 1) ≤ 1,048,576

It counts each entry as if its whole text had to be read anew. So it holds whoever has failed before.

| Context | Words of settings | Holds up to |
| --- | --- | --- |
| 4,096 | up to 4,101 | 255 sequences |
| 131,072 | up to 131,077 | 7 sequences |

* **`Everybody_fits dialect ground`** is the condition for a proof. The sequences are those of the first port. [`goes_next`](../goes_next) rests on it.
* **`all_fit(sequences, context, settings)`** is the same as a program, for a line at the start of a worker. `said_yes` proves that its yes means the condition, and `whenever_all_fit` that it never says no by mistake. The [first engine's worker](../../../framework/first/README.md#how-often-a-running-reply-gets-a-token) asks it.
