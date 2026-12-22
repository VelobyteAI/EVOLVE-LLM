# Supply a computation

A callable is a shared library with the three functions in [callable.h](callable.h). The [law](../law/specs/Callable.antt) states what they owe. The worker loads the library that its configuration names. A drafter is a second callable with the same interface. Its answers may be wrong.

All words are 32-bit, unsigned and in the host's byte order. The worker makes one call at a time.

## Open

`callable_open(config, config_bytes, limits, 3, offers, 2)` prepares the computation. `config` holds the bytes that the operator wrote for this callable, which the worker does not read. The limits are the number of sequences, the longest sequence in tokens and the size of the vocabulary. There may be more sequences than requests in progress. Return 0 when ready and any other value on failure. Every sequence starts empty.

The callable writes two offers.

| Offer | Meaning |
| --- | --- |
| `modes` | How many ways it can carry out a step, at least one. All give the same answers. They may differ in anything else, such as whether the host launches each piece or the device runs on its own. |
| `draw` | The most tokens it can choose and append by itself in one entry. Zero if the worker has to supply every token. |

## Step

`callable_step(mode, batch, batch_words, next, next_words)` carries out one step in a mode below `modes`. `batch` holds entries one after another, each `sequence, source, keep, count, draw, want` followed by `count` tokens.

| Word | Meaning |
| --- | --- |
| `sequence` | The sequence to replace, below the first limit. It appears as a `sequence` at most once in a batch. |
| `source` | The sequence whose history to start from, as it was before the step. Often `sequence` itself. |
| `keep` | How many tokens of that history to start with. Zero starts afresh. |
| `count` | How many tokens to append, at least one. |
| `draw` | How many more to append, each being the token chosen at the position before it. At most the offer. |
| `want` | How many answers the worker reads: those for the last `want` of the `count + draw` appended positions. From 1 to `count + draw`, and at least `draw + 1` if `draw` is not zero, so that the worker learns every drawn token and the one after them. |

A sequence that is only a `source` does not change. Nothing here says prefill or decode: those are ways to carry out an entry.

`next` has `want` words for every entry, in the order of the batch and of the positions. Write there the token that the model chooses after the history up to and including the token at each of those positions. The other positions need no logits. The choice is the lowest index with the greatest logit. If an entry fails, write `CALLABLE_FAILED` in all of its `want` words. That sequence's history is then unknown, and the worker uses it again only with `keep` zero. Sequences that are not in the batch do not change.

Return 0 if the batch was carried out, even if some entries failed. Any other value means that every entry failed.

Batching, padding, caches, paging, placement and devices are the callable's own. Keep no pointer after a call returns.

## What the answers depend on

An answer must depend on the history alone. It may not depend on which other entries share the batch, on the mode, or on how the history arrived. The worker's guarantees about which text it returns rest on this.

Floating-point arithmetic often falls short of it, because the shape of a computation changes how sums are rounded. Then the guarantees hold only up to that difference: a request can get another reply than the same request would get alone. Everything else the worker guarantees is unaffected.

Measure the difference before you serve. `check --allow COUNT` from [the checker](../../callables/check/README.md) accepts up to `COUNT` differing answers in each comparison and prints how many there were. Without `--allow` it accepts none. For Qwen3-0.6B on a CPU, `float32` had no differing answers and `bfloat16` had [about one in a hundred](../../callables/torch/README.md#floating-point).

## Close

`callable_close` releases everything. The worker calls it once, after its last step.
