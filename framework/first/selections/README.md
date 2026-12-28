# Engines by name

Each folder here is a whole engine for one kind of load, and the folder's name is the engine's name. `ls framework/first/selections` shows them. Their pages say what each is for.

`fair` was here for a few long documents among many short questions. It could leave replies standing still and read documents again and again, so take [`smooth`](smooth) instead: it lets questions in by order of arrival.

## Compare one with the default

Do steps 1 and 2 of [START.md](../../../START.md) first. They build the default engine into `$WORK/image`. Then, in the same shell:

```bash
export NAME=smooth SERVE_CONFIG=configs/qwen3-gpu-vllm-small.toml
mkdir "$WORK/$NAME"
SELECTION=framework/first/selections/$NAME RUN_RESULTS_DIR=$WORK/$NAME framework/first/build
cat workloads/*.jsonl > "$WORK/load.jsonl"
for engine in image "$NAME"; do ./measure "$WORK/$engine" "$SERVE_CONFIG" "$WORK/load.jsonl"; done
```

`measure` starts the engine, sends the load, prints one line and stops the engine again. The engine's page says which numbers to look at. Run the last line several times, because single runs differ. It takes its times at the client, so it needs no [meter](../../../callables/meter/README.md). Without one it can't say whether a call failed and was asked again, because nobody counted. Your own load is the better test: one request per line, with `at` in seconds, `content` and `max_tokens`.

Behind the meter no two calls overlap. So compare an engine that keeps two calls going without it, as with the configuration above.

`replies` is a digest of all replies. With a model in `float32` it is the same for every engine. In `bfloat16`, as here, it may differ between two right engines, because a batch of another size rounds differently.

To serve the engine, pass its folder to `serve`:

```bash
./serve "$WORK/$NAME" "$SERVE_CONFIG"
```

## Vary the default

The default's log names its back by one word, `live_back`. A search finds nothing to vary in a name, so open it first. One more line in the log does that, and `state` prints the engine written out:

```bash
sed '$ s/)$/ (rewrite (yield 1) live_back.live_back_is 0 forth))/' framework/first/conversing-log > "$WORK/opened"
framework/first/build ask -p "$PWD/contract/promises/conversing" -l "$WORK/opened" state
```

Then take the term that stands after `yield`, put a new name where something shall vary, such as `size` in `(fixed_chunk.fixed_chunk size)`, and ask what fits there:

```bash
framework/first/build ask -p "$PWD/contract/promises/conversing" parts 5 '(engine TERM)'
```

`values` are the numbers that a search tries. `candidates` in place of `parts` prints a log for each of them. You can also write any other number that meets the part's condition. With every place filled, `candidates` prints the log for that one engine, or none if a number isn't allowed.

To exchange a whole part, [`instead`](../INSTEAD.md) is easier. It opens the name by itself.

## Add one

A new folder is all it takes. It holds:

* **`log`**, the engine, as [`candidates` prints it](../README.md#choose-an-engine). Or **`back`**, if only the back is different, or **`front`**, if something stands around the front. A folder may hold both of these, but neither beside a `log`.
* **`problem`**, one line with the name of the [problem](../../../contract/promises) it is built for.
* **`README.md`**, which answers these questions, in this order:
  1. Which load is it for? One sentence in which a person with that load recognizes it, before any package is named.
  2. What does it do differently from the default?
  3. Which numbers of `measure` should show it, and what does it cost?
  4. What doesn't it do?

**A `back` takes its front from the problem's own log,** `NAME-log`, so a change there reaches it by itself. It reads `(back STEPS PART)`. `PART` stands in place of the back in that log. `STEPS` are `name` or `state` lines and may be missing. They go before the `bind`, and the word `back` in them means the part. If EVOLVE doesn't find the proof because it would have to go too deep, a line that says what the back does helps, for `conversing` and `answering` this one:

```
(back
  (state (contract.Always_backs_within dialect ground back))
  (storing.storing ...))
```

**A `front` stands around the problem's own front.** It reads `(front STEPS PART)`, and the word `front` in it means the front in `NAME-log`. It has to stand in `PART` exactly once:

```
(front (refusing.gated (refusing.seats dialect) front (waiting_limit.waiting_limit 64)))
```

The back is then the one in `NAME-log`, or the one in the folder's own `back`. So to put a front before another selection's back, copy both files into one folder with `problem`; the back has to fit that problem.

`SELECTION` takes the folder, whichever of these it holds, and the problem is then the one named in it. The whole log that was built lies with the worker as `made_from`. A [standing worker](../INSTEAD.md) made from it is no longer taken once the problem's log has changed.

Every build proves the engine anew, so what runs is always proved. `try` builds every `back` and `front` that a change concerns. Nothing checks yet that every `log` here still builds, for example after a new version of EVOLVE.
