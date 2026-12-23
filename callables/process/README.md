# A computation in another process

`process.so` starts the command in its configuration and passes every call to it. The configuration is a JSON object with `command`, a list of strings. The child receives the whole object, so its own settings go beside `command`.

```json
{"command": ["python3", "callables/process/serve.py", "callables/torch/model.py"], "model": "Qwen/Qwen3-0.6B", "dtype": "float32", "device": "cpu"}
```

Relative paths start at the worker's working directory.

## What a Python file provides

[serve.py](serve.py) loads the file named after it and calls `open(config, limits, budget)`, which returns a function and the number of modes. The function is `forward(mode, moves, rows)`.

* `moves` lists `(source, target, keep)`. Copy that much state between sequences, all as it was before the call, before anything else.
* `rows` lists `(sequence, history, tokens, want)`. The state of `sequence` already covers `history`. Discard anything beyond it.
* Return one list per row with the choices after its last `want` tokens, or `None` for a row that failed. `want` can be zero when a long entry is split. An exception fails every row in that call.

A file that can keep computed state outside the sequences returns two more values: a list of its [stores](../../framework/vendor/CALLABLE.md#settings-stores-and-reports) as `(name, places, lasting)`, and a function `carry(source, target, length)`. It copies the first `length` tokens' state from one place to another. A place is a pair of a store and a number in it, and store 0 is the sequences. [torch](../torch/README.md) is an example.

`serve.py` does the rest. It remembers which text is where, carries out `save`, `find` and `keep`, compares tokens, takes the longest text that agrees if that is more than the entry keeps, and computes the remainder. If `carry` raises, that place counts as empty and nothing is lost but time. An entry whose sequence another entry of the batch starts from does not use a store. Settings are not offered yet, and `tell` is ignored.

`serve.py` keeps the histories, refuses unlawful entries, splits long ones so that no call has more than `budget` tokens (2048 by default), and draws by feeding choices back. `draw` in the configuration is its offer, 16 by default. Drawing saves trips between processes. It still launches every token from Python.

## Messages

All words are 32-bit in the host's byte order. The socket is the child's standard input. Its standard output goes to the worker's standard error.

| Message | Content |
| --- | --- |
| Open | The three limits, the size of the configuration in bytes, the configuration |
| Step | The mode, the number of words in the batch, the batch |
| Reply | A status, the number of words that follow, the words: the offers, or the answers and a report. None follow a status other than zero. The offers are the two of `callable_open` and, if the child has them, the one of `callable_begin` and the words of `callable_extras`. |

The end of the stream means close. The child answers in the order of the steps. It may be sent more steps before it has answered.

## Work in flight

`process.so` also exports [the functions for work in flight](../../framework/vendor/CALLABLE.md#work-in-flight). It writes each batch to the child without waiting and hands back replies as they arrive, so the next batch is already there when the child finishes one. `serve.py` remembers its choices and offers tokens that name them. A Python file has nothing to do for this: `forward` sees plain tokens.

## Failure

If the child exits, closes the socket or sends a malformed reply, the call fails, the child's process group is killed and the child is reaped. Every later step fails. The library does not start a new child. Descriptors other than the first three are not inherited.

A child that is alive but silent blocks the call for as long as it lives, because a model can take minutes to load. Put a time limit around the worker if you need one. Close gives the child ten seconds and then kills its group.
