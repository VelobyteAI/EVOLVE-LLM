# Check a callable

```sh
callables/build build/callables
build/callables/check LIBRARY CONFIG SEQUENCES LENGTH VOCABULARY
```

`CONFIG` is a file with the bytes that the callable is given. Use at least 3 sequences and 16 tokens. The number of steps grows with both, so start small, such as 5 sequences of 48 tokens. The checker feeds random prompts, follows the callable's own choices one token at a time in fresh sequences, and takes those answers as the reference. It exits 0 if every check passes, 1 if any fails and 2 if it could not run.

| Check | What must give the reference answers |
| --- | --- |
| `open` | It opens and writes its offers |
| `chunks` | The same tokens in one call and in pieces |
| `rollback` | Continuing after wrong guesses were forgotten |
| `reuse` | A used sequence started afresh |
| `idle` | A sequence that sat out while others ran |
| `forks` | A fork, its source afterwards, and two sequences exchanged in one step |
| `draws` | Tokens the callable draws itself. Skipped if it offers none. |
| `wants` | The last few answers only, with draws and in changing modes |
| `modes` | Every offered mode, alone and in turn |
| `batches` | Random batches with guesses, forks and changing modes |
| `stores` | The same texts beside random `save`, `find` and `keep` notes, also for places that do not exist. Skipped if no store is offered. A callable run by `serve.py` also prints how many copies had no room. |
| `shares` | The same texts in memory that the sequences share, filled to the last step, while texts grow, shrink, start from each other and are given back. Skipped if the callable shares none. If the memory is too small for all sequences at full length, the checks above are left out. |
| `settings` | With `--settings WORDS` only: a text under these settings, whole, in pieces, with draws and beside entries without settings. `WORDS` are the words of one request, such as `0 1 49` for the value 1 of the first setting of the menu. They have to change something. |
| `waits` | With `--settings WORDS --waits` only: an entry under these settings that is [not ready yet](../../framework/vendor/CALLABLE.md#schemas) at first, asked again until it is. Entries beside it get their answers. Without `--waits`, no entry may be unready. |
| `illegal` | With `--illegal` only: a token outside the vocabulary or an unlawful `want` fails its entry and nothing else. The interface does not ask for this. |
| `answered` | No lawful entry fails |
| `form` | Answers are in range, an entry fails in all its words or none, and nothing else is written |
| `close` | It closes and leaves no child process |

`--allow COUNT` tolerates that many different answers in each check that compares them, and reports them as `near`. Use it only for a model whose arithmetic changes with the batch, and look at the count.

The checker sees only choices. It cannot tell whether they are the right ones for the model, whether ties go to the lowest index, or whether a hang will end. Compare a model with another implementation for the first.

`check --flight --block TOKENS` is for a callable that gives out its memory in blocks of that size. Half of its calls go ahead with every entry, and texts are cut so that they end at the end of a block. Use at least five blocks as the length: with random calls alone, a call hardly ever goes ahead just there.

`check --flight` takes the same library, configuration and limits, and checks only [work in flight](../../framework/vendor/CALLABLE.md#work-in-flight). It makes 200 random calls one at a time, then sends them all before it reads an answer, then keeps at most two unanswered, each time in a new process. Half of the entries that go on from a text name a token still to come. All answers have to agree. The library has to offer both ways. With `--failing`, some entry has to fail, and the same ones each time. The [toy](toy.py) can answer late, as a device does. If the callable [reports guesses](../../framework/vendor/CALLABLE.md#settings-stores-and-reports), each has to be for an entry of its call, at a place that its answers reach, and made of real tokens.

[later.py](later.py) keeps several calls out under a schema and plants two faults, in which a choice is made before the answer it rests on has been read. [ahead](ahead) does the same through a built worker that takes schemas, given its folder and a run configuration.

[test](test) runs the checker on a [toy callable](toy.c) with one deliberate fault at a time and requires the matching check to fail. It also breaks the [process](../process/README.md) child in several ways. [dying.c](dying.c) is a child that ends at a chosen call, before, in the middle of or after its reply, on a token, or while it starts. It can also answer with an error: once, for a token, a sequence or a call that is too large, or for everything. `--settings WORDS` gives half of the entries in flight these words as their settings. `--against CONFIG` takes the answers of another configuration as the reference, here those of a child that lives. `--leave` closes the callable while its child is still starting.

[found.py](found.py) runs every file `*_test.py` in `callables`, and `test` calls it at the end. No list names them. Each file says itself what it needs and how many seconds it may take, at most 180, in a line like this:

```python
NEEDS, SECONDS = ("vllm", "tokenizer"), 120
```

`()` needs nothing. `tokenizer` and `model` are folders, and `card` is the configuration of a callable on a machine with a card. They are given by `TOKENIZER`, `MODEL` and `CARD`, and handed to the test in the order it names them. Every other word is a Python module that has to be there. A file without the line fails, and so does a test that fails or takes longer. **What is missing is printed as NOT RUN with the reason, and the last line counts those that ran, passed, failed and didn't run.** So exit 0 means that nothing that ran has failed, and that line says how much ran. Tests with a card run one after the other, all others beside each other. [found_test.py](found_test.py) checks it.

**Right answers don't show that nothing went wrong.** [process](../process/README.md) starts a child that ends anew and asks everything again. So the tests here and for vLLM run the checker through [lived](lived): a run that passes fails all the same if its stderr tells of a start anew. A case that wants one says so with `ANEW=planted`. A call that fails in a process that lives is asked again too, and a copy for a store that fails is done without. `serve.py` writes where each such error came up, `lived` counts them, and the run fails as well, unless the case names what it planted: with `FAILED='after staging'` an error whose own trace fits that pattern is allowed, and any other still fails the run. An answer that isn't ready yet is no failure. To test a callable of your own like that, write `callables/check/lived` in front of the checker's command.
