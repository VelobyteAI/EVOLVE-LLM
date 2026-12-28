# EVOLVE-LLM

A serving engine for language models that is proved, and built from parts you can choose. It speaks the OpenAI chat API and does everything around the model: reading requests, deciding what goes into each call, reusing earlier work and writing the replies. The model itself runs on a [callable](framework/vendor/CALLABLE.md), such as [vLLM's kernels](callables/vllm) or [torch](callables/torch). Kernels are not part of this project.

**[Start a server](START.md)**

| | |
| --- | --- |
| [The contract](contract) | What a client is promised, and every setting, in one folder |
| [The library](library/engine) | The parts, each an [EVOLVE](evolve) package with its proof |
| [Mechanisms](library/engine/MECHANISMS.md) | What vLLM and SGLang do, and which of it a part here covers |
| [The worker](framework/first) | How an engine is chosen, built and linked, and what is proved of the result |
| [Contributing](CONTRIBUTING.md) | A proved new part merges by itself |

## How it fits together

```text
clients ── connect ── the selected engine ── connect ── calling ── the callable
```

[`framework/connect`](framework/connect) moves bytes between sockets and the engine, and [`framework/calling`](framework/calling) between the engine and the callables, each in a process of its own. Neither knows what is inside the engine. EVOLVE joins the engine from the library according to [one selection](framework/first/conversing-log), and Rattle proves it. To choose other parts, [list the places and what fits them](framework/first/README.md#choose-an-engine).

## Configuration

One [file](configs), in TOML, names the [model](models), its tokenizer files, the limits, the port and the callable.

A model's profile consists of two files:

* **What a family shares** is in [`models/families`](models/families): checksums of the tokenizer's files, with the chat template, and of the end tokens, the size of the vocabulary, and the template as the engine writes it.
* **Each published size** has a small file of its own in [`models`](models). It names its family and says its name, its revision and the checksum of its `config.json`. The family's file doesn't know of it.

`model` in the configuration names the small file. For a size without one, put `families/qwen3` there, for example, and in `name` what the model is called. Every reply carries that name, and a request for another one is refused. [`prepare`](prepare) refuses a model whose files don't fit, and says which one it is. A profile that was derived when both were still one file is refused as well: remove it from `models` and run [`derive`](START.md#a-model-without-a-profile) again.

The family's file also says how a prompt ends. [`qwen3.json`](models/families/qwen3.json) ends it with an empty think block, so the model answers without thinking first, as with `enable_thinking=false` in Qwen's own template. That template and vLLM leave thinking on by default.

**[`contract/settings.toml`](contract/settings.toml) lists every setting with its meaning and its value.** A configuration says only what it changes, and [the contract](contract/README.md#settings) says what else there is to know. Four things don't fit into a line there:

* `context`: `prepare` refuses one above the `max_position_embeddings` in the model's `config.json`.
* `capacity`: the callable has to offer as many sequences. [How many to set](START.md#how-many-places)
* `always_greedy`: without it, a request with a `temperature` above 0 is refused, unless the callable takes them. Where [the engine passes a temperature on to the callable](framework/first/README.md#an-engine-for-chat-behind-veils), the worker does not start with it, unless the callable has `menu = false`.
* `callable`: **let it load its model from `{assets}`,** as our configurations do. If it names another model with the same vocabulary, nothing notices.

Most need only a restart. After a change to `[model]` or `[[callable]]`, run [`prepare`](START.md#change-something) again, because their files lie beside the worker. The proof holds for whatever limits the worker reads, and for whatever model: what it has to know of one stands in files that [`profile.py`](framework/tools/profile.py) writes. So one build serves every model that has a [profile](models).

## Measure

`./measure BUILD CONFIG WORKLOAD` runs one of the [workloads](workloads) and prints times and a digest of the replies. If the configuration has the [meter](callables/meter/README.md), it also prints what the callable was asked for. Two engines for the same model and data type give the same digest at `float32`. Use a [configuration with the meter](configs/qwen3-cpu-metered.toml).

`longer_than_allowed` names [the maximums](contract/README.md#the-three-maximums) that this load broke: `waiting_ms` for the slowest first piece of a reply, `standing_still_ms` for the longest gap within one.

It stops if a request isn't answered. For an engine that may refuse, `./measure --refusals BUILD CONFIG WORKLOAD` counts those who got status 429, prints how many of how many, and gives its times over the answered only. **Look at both together:** whoever refuses half the load looks fast. Any other status still stops it.

## Limits

* The default engine passes `temperature`, `seed` and the like on [to a callable that takes them](framework/first/README.md#an-engine-for-chat-behind-veils). Without a `temperature`, and with a callable that takes none, replies are the model's most likely tokens. Such a callable's server refuses one above 0 by name.
* Tools and several replies are refused by name.
* The server has no keys and no TLS. [Put a proxy in front of it](PROXY.md) to let others reach it.
* Requests wait when all sequences are in use. The library has parts that refuse instead, which the default selection doesn't use.
* If the callable is lost, the worker exits with 8, so that whatever supervises it can start it again.

[Apache 2.0](LICENSE)
