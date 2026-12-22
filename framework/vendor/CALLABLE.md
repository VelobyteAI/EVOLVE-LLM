# Supply a computation

A callable is a shared library with the three functions in [callable.h](callable.h). The [law](../law/specs/Callable.antt) states what they owe. The worker loads the library that its configuration names. A drafter is a second callable with the same interface. Its answers may be wrong.

All words are 32-bit, unsigned and in the host's byte order. The worker makes one call at a time.

## Open

`callable_open(config, config_bytes, limits, 3)` prepares the computation. `config` holds the bytes that the operator wrote for this callable, which the worker does not read. The limits are the number of sequences, the longest sequence in tokens and the size of the vocabulary. Return 0 when ready and any other value on failure. Every sequence starts empty.

## Step

`batch` holds entries one after another, each `sequence, keep, count` followed by `count` tokens.

| Word | Meaning |
| --- | --- |
| `sequence` | Which sequence, below the first limit. A sequence appears at most once in a batch. |
| `keep` | How many tokens of its history to retain. The rest is forgotten. Zero starts it afresh. |
| `count` | How many tokens to append, at least one. |

`next` has one word for every appended token, in the order of the batch. Write there the token that the model chooses after the history up to and including that token. The choice is the lowest index with the greatest logit. If an entry fails, write `CALLABLE_FAILED` in all of its words. That sequence's history is then unknown, and the worker uses it again only with `keep` zero. Sequences that are not in the batch do not change.

Return 0 if the batch was carried out, even if some entries failed. Any other value means that every entry failed.

Batching, padding, caches, paging, placement and devices are the callable's own. An answer may not depend on which other entries share the batch. Keep no pointer after a call returns.

## Close

`callable_close` releases everything. The worker calls it once, after its last step.
