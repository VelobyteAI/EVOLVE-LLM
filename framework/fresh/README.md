# On a fresh machine

[`run`](run) takes a machine with an NVIDIA card from nothing to timings of our server beside vLLM's own, with one command. It is meant for machines rented by the hour. It checks the machine, installs [vLLM's pinned packages](../../callables/vllm/requirements.txt), fetches the models, starts both servers in turn and runs [`measure`](../../measure) with one load after the other.

**It has not been run on a rented machine yet.** On our own it went from an empty folder to answers from both servers, with Qwen3-1.7B and set up to look like a machine without a CUDA toolkit. The step that installs missing system tools had nothing to do there.

## Prepare

The worker is built elsewhere, because that proves the engine. One worker serves every model. Put it into a folder with the engine's name, and write the commit it was built from into `commit`:

```text
workers/commit
workers/welcoming/offline.verdict
```

Several engines, each in a folder of its own, take turns with vLLM's server. The commit has to be on GitHub. `offline.verdict` is in the artifact `worker` that a `build/` branch leaves.

### Loads

Without `--loads`, every round runs the files in [`workloads`](../../workloads). For your own, give a folder with one folder for each round, and in it files in the form of `workloads`. They run in the order of their names:

```text
loads/a/0-warm.jsonl
loads/a/1-burst.jsonl
loads/b/0-warm.jsonl
loads/b/1-burst.jsonl
```

Each server starts once in a round and runs all loads of that round. **So it is warm from the second load on, ours and vLLM's alike:** kernels are compiled, and both may still hold texts of earlier loads. Give each load its own prompts, or a later one profits from an earlier one. The very first load is a single short question. Begin with loads that you don't count, one with long prompts alone and in groups and another with many short ones, because vLLM compiles separate kernels for several numbers of sequences.

`measure` sends every request at its time and doesn't wait for replies. Its numbers are for a load as a whole, so it can't tell the edits from the stories in a mixed one. A client of your own can: if the folder of loads holds a Python file called `client`, that is called instead, with the server's address, the model and the file of the load. It prints one JSON object.

## Run

```bash
scp -r framework/fresh/run workers loads HOST:
ssh HOST 'mkdir -p results; nohup ./run workers --loads loads > results/log 2>&1 &'
while sleep 60; do rsync -a HOST:results/ results/; done
```

| Option | Default | Meaning |
| --- | --- | --- |
| `--minutes` | 90 on EC2, none elsewhere | The machine shuts down after this time, whatever happens. This is set before anything else. `none` sets no limit. Elsewhere than on EC2 you have to say it. |
| `--linger` | 15 | Minutes from the end, good or bad, to the shutdown, for fetching the results |
| `--card` | any | Stop unless the name of the card contains this, such as `A10G`, `L4` or `L40S` |
| `--configs` | `qwen3-8b-gpu-vllm-16` | The names of the configurations in [`configs`](../../configs), in quotes. Each names a model and its limits. |
| `--rounds` | 3 | How often each server is started, in changing order. The folder of loads needs as many rounds. |
| `--loads` | `workloads` | The folder with the loads |
| `--port` | 8080 | The port of both servers. `run` stops if something else listens there. |
| `--results`, `--work` | `~/results`, `~/evolve-llm-work` | Where things go. A second run with the same `--work` keeps the environment and the models. |

`results` is written after every load, so an interruption loses one load at most:

| File | Holds |
| --- | --- |
| `measured.jsonl` | One line for every load: when, which configuration, which server (the engine or `vllm`), which round, how many seconds it took, and what `measure` says. The load `start` is the start of the server. The first one of each server compiles and takes longest. |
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
