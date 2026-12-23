# A worker for a back that names answers to come

This branch is for timing and is never merged. Its worker is proved for [`Always_welcomes_within`](../../library/engine/welcoming_within/specs/Lib.antt), which is `welcome.Always_welcomes` with one premise more: if a port offers `later`, the model's answers lie in the vocabulary. So it takes any back that meets `contract.Always_backs_within`. The premise is a promise of the callable, and nothing checks it.

| Selection | Back | How it meets the statement |
| --- | --- | --- |
| [`within-log`](within-log) | `guessing` | `Always_backs`, through `backs_within` or `welcomes_within` |
| [`within-drawing-log`](within-drawing-log) | `batched` | `welcome_old`, then `welcomes_within` |
| [`within-ahead-log`](within-ahead-log) | `async_ahead` | `welcome_backs_within`. It claims only `Always_backs_within`, as `overlapped` will. |

## Put `overlapped` in

1. Take the package and commit it. Its `package.evolve` needs a `know` whose conclusion is `(contract.Always_backs_within dialect ground (overlapped ground adviser))`. The problem gives `contract.Told dialect ground`, `narrowed.Plain ground` and `roomy.Few_ports ground`, and the selection gives `advising.Advises` of the adviser. Any other premise needs a statement that follows from these.

   ```bash
   git fetch origin
   git checkout -b try/within-overlapped origin/try/within-worker
   git checkout origin/try/overlapped -- library/engine/overlapped
   ```

2. Write `framework/first/within-overlapped-log`. Only the last argument of `joint.together` differs from the other selections:

   ```
   (log
     (state (serving.Told dialect (narrowed.narrowed ground)))
     (state (contract.Narrowed ground (narrowed.narrowed ground)))
     (bind engine (joint.together serving.Client serving.Handle packing.Channel (welcome.welcome book (front.front dialect)) (overlapped.overlapped ground (ranking.ranking (guessing.places ground) shortest_prefill.shortest_prefill least_recent.least_recent 512 64)))))
   ```

3. Add `within-overlapped` to the list of names in [`try.yml`](../../.github/workflows/try.yml) and push the branch. The run admits the package and links the worker.
4. Set `SELECTION: framework/first/within-overlapped-log` in [`build.yml`](../../.github/workflows/build.yml) and push the commit as `build/within-overlapped`. `PROBLEM` and `SERVE_CONFIG` are set already.

## Compare and time

Fetch the new worker and one with `batched`, which starts no call before the last one is answered. `RUN` is the number of a build run.

```bash
callables/build build/callables
gh run download RUN -n worker -D build/overlapped
gh run download RUN -n worker -D build/drawing
jq '.callable.config.dtype = "float32" | .callable.config.engine.gpu_memory_utilization = 0.945' configs/qwen3-gpu-race.json > build/exact.json
cp configs/qwen3-gpu-race.json build/race.json
for back in overlapped drawing; do
  for kind in exact race; do
    mkdir "build/$back-$kind"
    "$ASSET_PYTHON" -I -S framework/tools/profile.py "build/$kind.json" "build/$back-$kind"
    cp "build/$back/offline.verdict" "build/$back-$kind/"
  done
done
```

First the replies. `replies` has to be the same for both:

```bash
for back in drawing overlapped; do ./measure "build/$back-exact" build/exact.json WORKLOAD; done
```

If it is, the time, in turn and more than once:

```bash
for round in 1 2; do for back in drawing overlapped; do ./measure "build/$back-race" build/race.json WORKLOAD; done; done
```

`WORKLOAD` is a file like those in [`workloads`](../../workloads). For the time take 16 requests that all start at 0, with long replies and texts that share nothing. `async_ahead` sends a call ahead only while no question waits, so more requests than sequences show little of it.

* **Leave [the meter](../../callables/meter/README.md) out.** It doesn't pass on that the callable takes calls in flight, so nothing overlaps behind it. On this branch `measure` runs without its report and then prints times and the digest only.
* The card has to be free. With 12 GB, `float32` and 16 sequences of 2048 tokens just fit.
* The callable has to overlap calls itself. The one for vLLM does so since #204, which this branch contains.
