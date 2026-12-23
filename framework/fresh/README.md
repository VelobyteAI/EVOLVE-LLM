# On a fresh machine

[`run`](run) takes a machine with an NVIDIA card from nothing to timings of our server beside vLLM's own, with one command. It is meant for machines rented by the hour. It checks the machine, installs [vLLM's pinned packages](../../callables/vllm/requirements.txt), fetches the models, starts both servers in turn and runs [`measure`](../../measure) with every file in [`workloads`](../../workloads).

**It has not been run on a rented machine yet.**

## Prepare

Workers are built elsewhere, because that proves the engine. Lay them out like this, and write the commit they were built from into `commit`:

```text
workers/commit
workers/qwen3-8b-gpu-vllm-16/offline.verdict
workers/qwen3-8b-gpu-vllm-16/profile.json
```

A folder has the name of its configuration in [`configs`](../../configs). For several engines with one configuration, add `@` and a name, as in `qwen3-8b-gpu-vllm-16@smooth`. vLLM's server is then measured only beside the one without `@`. The commit has to be on GitHub. The files are those of the artifact `worker` that a `build/` branch leaves.

## Run

```bash
scp -r framework/fresh/run workers HOST:
ssh HOST 'mkdir -p results; nohup ./run workers > results/log 2>&1 &'
while sleep 60; do rsync -a HOST:results/ results/; done
```

| Option | Default | Meaning |
| --- | --- | --- |
| `--minutes` | 90 on EC2, none elsewhere | The machine shuts down after this time, whatever happens. This is set before anything else. `none` sets no limit. Elsewhere than on EC2 you have to say it. |
| `--linger` | 15 | Minutes from the end, good or bad, to the shutdown, for fetching the results |
| `--card` | any | Stop unless the name of the card contains this, such as `A10G`, `L4` or `L40S` |
| `--only` | all | The names of the workers to run, in quotes |
| `--rounds` | 3 | How often every workload is run on each server, in changing order |
| `--results`, `--work` | `~/results`, `~/evolve-llm-work` | Where things go. A second run with the same `--work` keeps the environment and the models. |

`results` is written after every run, so an interruption loses one run at most:

| File | Holds |
| --- | --- |
| `measured.jsonl` | One line for every run: when, which worker, which server, which load, and what `measure` says. Round 0 is the first start, which compiles. |
| `seconds` | How long each step took |
| `state` | Beginning, end, and why it stopped |
| `machine`, `packages` | What it ran on |
| `logs` | What the servers said |

vLLM's own server gets the same model, limits, attention backend, graphs and memory for its cache from the configuration, through [`serve`](serve). It answers without thinking and with the most likely token, as ours does. It gets no other settings, so it doesn't guess.

## Rent on AWS

* **The image needs a driver** of version 580 or newer. AWS offers images for deep learning that have one. `run` installs none.
* **A shutdown must end the costs.** Launch with `--instance-initiated-shutdown-behavior terminate` and a disk that is deleted with the machine.
* **Set the limit at launch as well,** since `run` can't set one if it never starts: give the machine a start script (`--user-data`) with `shutdown -h +120` in its second line, after `#!/bin/bash`. `run` replaces it by its own.
* **Take at least 8 virtual cores,** because the first start compiles.
* **Put no credentials on it.** The repository and the models are public, and the workers are copied.
