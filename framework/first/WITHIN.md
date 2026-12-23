# A worker for a back that names answers to come

This branch is for timing and is never merged. Its worker is proved for [`Always_welcomes_within`](../../library/engine/welcoming_within/specs/Lib.antt), which is `welcome.Always_welcomes` with one premise more: if a port offers `later`, the model's answers lie in the vocabulary. So it takes any back that meets `contract.Always_backs_within`. The premise is [a promise of the callable](../vendor/CALLABLE.md), and the worker does not check it. The callables for vLLM and `transformers` refuse logits of another width than the vocabulary.

| Selection | Back | How it meets the statement |
| --- | --- | --- |
| [`within-log`](within-log) | `guessing` | `Always_backs`, through `backs_within` or `welcomes_within` |
| [`within-drawing-log`](within-drawing-log) | `batched` | `welcome_old`, then `welcomes_within` |
| [`within-ahead-log`](within-ahead-log) | `async_ahead` with 16 questions in a call, which [`wider_batch`](../../library/engine/wider_batch) allows | `welcome_backs_within`. It claims only `Always_backs_within`. |
| [`within-overlapped-log`](within-overlapped-log) | `overlapped`, from commit ab148ca | `welcome_backs_within`, from `overlapped_does` |

## Put another `overlapped` in

The selection stays as it is while `package.evolve` keeps its `overlapped_does` and `overlapped_open`. If a term changes, it is the last argument of `joint.together` in [`within-overlapped-log`](within-overlapped-log).

```bash
git fetch origin
git checkout -b build/within-NAME origin/build/within-overlapped
git rm -rq library/engine/overlapped
git checkout COMMIT -- library/engine/overlapped
git commit -m "Trial: another overlapped"
git push origin build/within-NAME
```

`build/within-overlapped-3` was made this way, from 03abacb. The run proves the package with the engine, links the worker for [the race](../../configs/qwen3-gpu-race.json) and keeps it for a week. That branch takes the facts of the model from `framework/first/profile/race.json` and not from the tokenizer, so the run doesn't depend on Hugging Face. They hold for this configuration only. For another back, change `SELECTION` in its `build.yml`. To admit the package too, push the change to a branch `try/NAME` made from this one. [`try.yml`](../../.github/workflows/try.yml) lists the selections that it links.

## Compare and time

Fetch the new worker and one with `batched`, which starts no call before the last one is answered. Build both from the same commit of the default branch: `build/within-drawing-2` goes with `build/within-overlapped`. `RUN` is the number of a build run.

```bash
callables/build build/callables
gh run download RUN -n worker -D build/overlapped
gh run download RUN -n worker -D build/drawing
jq '.port = 8123' configs/qwen3-gpu-race.json > build/race.json
jq '.port = 8123 | .callable.config = {command: ["python3", "{root}/callables/process/serve.py", "{root}/callables/check/toy.py"], late: 40, draw: 0}' configs/qwen3-gpu-race.json > build/toy.json
for back in overlapped drawing; do
  for kind in toy race; do
    mkdir "build/$back-$kind"
    "$ASSET_PYTHON" -I -S framework/tools/profile.py "build/$kind.json" "build/$back-$kind"
    cp "build/$back/offline.verdict" "build/$back-$kind/"
  done
done
```

First the tokens, without the card. The next token of [the toy](../../callables/check/toy.py) depends on every token before it and on their order, and it answers late, as a device does. `replies` has to be the same for both, for every workload:

```bash
for work in workloads/*.jsonl; do for back in drawing overlapped; do ./measure "build/$back-toy" build/toy.json "$work"; done; done
```

On the card, equal replies are not the measure, not even at `float32`: where the model's two best tokens are almost equal, the shape of a batch decides, and `batched` can differ from itself between two rounds. Compare each token told with the model's own first choice for the same text instead. It may miss by rounding only. Take the token ids that `serve.py` answered: the text of a reply, encoded again, can give other tokens than those that were told, and then shows large misses that aren't there.

Then the time, in turn and more than once:

```bash
for round in 1 2; do for back in drawing overlapped; do ./measure "build/$back-race" build/race.json WORKLOAD; done; done
```

`WORKLOAD` is a file like those in [`workloads`](../../workloads). Take requests that all start at 0, with short prompts, long replies and texts that share nothing: 16 for full sequences and 64 for a queue. `async_ahead` sends a call ahead only while no question waits, so a queue shows little of it.

* **Leave [the meter](../../callables/meter/README.md) out.** It doesn't pass on that the callable takes calls in flight, so nothing overlaps behind it. On this branch `measure` runs without its report and then prints times and the digest only.
* **A slow client hides the difference.** `measure` reads each stream in Python while the worker runs. For tokens per second, use a client that only reads bytes and parses them afterwards.
* The card has to be free.
* The callable has to overlap calls itself. The one for vLLM does so since #204, which this branch contains.
