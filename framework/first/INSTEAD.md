# What else could stand here?

An engine is a term made of parts, written in a file called a log. The present one is [`conversing-log`](conversing-log). Name a part that you find in it, and `instead` writes one new log for every part of the library that fits in its place. Everything else stays as it is.

```bash
framework/tools/instead shortest_prefill OUT
```

It needs `RATTLE_SDK`, as [the build](README.md#build-and-run) does. The new logs are in `OUT`, each named after the part it brings in.

## Questions you can ask

| Question | Command | Takes |
| --- | --- | --- |
| What else could order the questions? | `framework/tools/instead shortest_prefill OUT` | seconds |
| What else could guess the next tokens? | `framework/tools/instead sure_match OUT` | seconds |
| What whole engine instead? | `framework/tools/instead cut_guessing OUT` | about half a minute |
| Several cards: what else could share out the questions? | `PROBLEM=spreading framework/tools/instead least_loaded OUT` | seconds |
| Several cards: what else could run on each card? | `PROBLEM=spreading framework/tools/instead cut_guessing OUT` | about a minute |

The first use after a change of EVOLVE takes longer, because EVOLVE is built first.

Some parts go around another one. `begun_first`, for example, puts replies that have begun before the order it is given. Such a part is put around the one that stood there, so you see `(begun_first.begun_first shortest_prefill.shortest_prefill)`.

## Narrow it down

| Setting | Meaning |
| --- | --- |
| `PROBLEM` | What the engine has to do: `conversing`, `welcoming`, `spreading` or the path of a problem. `conversing` if you say nothing. |
| `SELECTION` | The log to start from, for example one that `instead` wrote. The present selection of the problem if you say nothing. |
| `ONLY` | A pattern for the names of the new parts, such as `ONLY=running_ahead`. |
| `CLOCK` | Seconds for each question to EVOLVE. |

If a part stands in several places, the first is taken and you are told. `least_recent:2` names the second.

## What the answer means

**A log means that the engine fits**: EVOLVE accepts it for this problem. It isn't built yet, and its worker isn't proved. That happens in the next step.

**It doesn't mean that the engine is faster.** The numbers in a new part are the first that the library lists, not the best.

**"Nothing found" doesn't mean that there is none.** The search has limits. A part that isn't mentioned at all has no statement that says it fits there.

`instead` reads what EVOLVE prints in the form that [its protocol](../../evolve/docs/protocol.md) describes, and skips what it doesn't know.

## Go on with one

```bash
SELECTION=OUT/response_ratio PROBLEM=conversing SERVE_CONFIG=configs/qwen3-cpu-metered.json framework/first/build
./measure "$RUN_RESULTS_DIR" configs/qwen3-cpu-metered.json workloads/distinct.jsonl
```

The first line builds the engine and proves its worker, the second measures it. `PROBLEM` has to be the one that the log was made for, also when you build. `RUN_RESULTS_DIR` is a new empty directory for each engine. [Build and run](README.md#build-and-run) says what else has to be set. Do the same with the present selection and compare. To change a second part, start from the log that you liked: `SELECTION=OUT/response_ratio framework/tools/instead sure_match NEXT`.
