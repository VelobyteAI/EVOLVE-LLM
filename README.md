# EVOLVE-LLM

One [serving law](library/engine/law/specs/Serve.antt) for caller-defined inputs, outputs and obligations. The reference Rattle engine serves deterministic chat through a fixed in-process numerical callable on Linux x86-64-v3. It accepts one HTTP/1.1 request per loopback connection and supports JSON and server-sent events.

The worker runs in local qualification. [EVOLVE](framework/selection/evolve) selects and proves the replaceable components at build time. The model is a [callable](framework/vendor/CALLABLE.md): any library with three functions. No production controller or automatic activation is enabled here.

[Start a server](START.md) on a GPU with vLLM.

## Request contract

Read [the caller law](CONTRACT.md) first. For every permitted continuation, the bound program must be able to receive it. Every execution must preserve legal response prefixes, resource ownership and generation. A supported request with capacity must run. Every obligation must settle under the stated environmental assumptions.

For a private test already listening on a reserved port, send a conversation that ends with a user message. It can start with a system message and include earlier replies. The example consumes one of the configured connections.

```bash
jq -nc --arg content "$PROMPT" '{
  model: "Qwen/Qwen4-35B-A3B",
  messages: [{role: "user", content: $content}],
  max_tokens: 16, temperature: 0, stream: true
}' | curl --noproxy '*' --no-buffer --silent --show-error \
    -H 'Content-Type: application/json' --data-binary @- \
    "http://127.0.0.1:${PORT:?}/v1/chat/completions"
```

Set `stream` to false for one JSON object with usage. A stream starts with the first token: a role event, then one content delta per Unicode scalar as the text is settled, a finish event and a single `[DONE]`. With `stop`, the worker holds back the last bytes that could still begin that text. If inference fails before the first token, the answer is an HTTP error. After that the stream ends with an error event and no `[DONE]`. Writes never block. What a slow client has not taken waits in memory, up to the size of its reply. This profile makes no first-token latency promise. The configuration fixes the limits. A fresh connection starts a new request.

## Run it

One [configuration](configs/qwen3-cpu.json) names everything: the [model profile](models), its tokenizer files, the limits, the port and the callable with its settings.

```bash
SERVE_CONFIG=configs/qwen3-cpu.json framework/tools/check-engine
./serve "$RUN_RESULTS_DIR" configs/qwen3-cpu.json
```

The first command proves and links the worker for that configuration. The second starts it and passes it the listening socket. An interrupt stops new connections, finishes the accepted ones and exits.

| Setting | Meaning |
| --- | --- |
| `context`, `max_tokens`, `default_tokens` | The longest sequence, and the largest and the usual reply |
| `capacity` | Requests computed at once. A further valid request gets status 429. |
| `connections` | Connections held at once |
| `request` | Optional. The largest request body in bytes, 65536 if absent. A configuration can raise it. A longer one gets status 400, and a client that is still sending may see a closed connection instead. |
| `callable` | The library to load and the settings to pass to it |
| `drafter` | Optional. A second callable whose guesses are added to a step. Wrong ones are discarded. |

Reading and tokenizing a request takes time nearly in proportion to its size, whatever it contains, and other requests wait for the tokenizing. On a busy desktop the worst inputs of 64 KiB took about 0.1 seconds and those of 1 MiB about 1.5 seconds. Raise `request` with that in mind.

### On another machine

The worker reads its files by the paths in the configuration at build time, so write them as they are on the node. `{root}` stands for this repository and `{assets}` for the tokenizer files, both where the build runs. A node needs Linux on x86-64-v3 with glibc and:

* `offline.verdict`, `tokens.bin`, `callable.conf` and `case` from the build, in one directory
* `serve` and the configuration
* the callable's library and whatever it uses, such as the [torch](callables/torch) or [vllm](callables/vllm) files, Python packages and weights

Run `build/callables/check` on the node first. It tests the callable with the hardware and data type you will serve with. The worker listens on 127.0.0.1, so put a proxy or a tunnel in front of it.

The [lookahead](library/lookahead.rt) asks the callable for the next tokens of every live request in one step. A plan decides which requests take part, in which of the callable's modes and how far ahead. [EVOLVE selects it](#evolve-integration). It can choose anything: an answer is used only for exactly the tokens it was computed from.

One worker owns an immutable model binding. Multiple workers can serve simultaneously on distinct endpoints. [Product](library/engine/law/specs/Product.antt) proves the rule for independent deployments indexed by any type. Shared resources require their joint obligations to be met. [The chat profile](CONTRACT.md#deterministic-chat-profile) defines marker handling, normalization, thinking channels, stopping and usage, including a budget exhausted before any visible answer.

## Which checks establish what

| Boundary | Checked statement | Remaining obligation |
| --- | --- | --- |
| [Application law](library/engine/law/specs/Serve.antt) | Every supported continuation is possible. Every run satisfies every prefix, joint authorization and eventual settlement under fairness. [Caller](framework/engine/specs/Caller.antt) derives the whole chat law for a continuing run of the worker. [Causal](library/engine/law/specs/Causal.antt) and [Product](library/engine/law/specs/Product.antt) provide constructions. | Fix the independent caller and deployment parameters, including the support and fairness domain. |
| [EVOLVE components](framework/tools/component) | EVOLVE proves the [application packages](library/programs), replays each [saved selection](framework/selection) and realizes its program for every input, with a promise to end without a panic. EVOLVE also proves that they only allocate. The worker links the same compiled crates, and its verdict checks their proofs. | A saved selection constrains its component. It cannot authorize the native worker. |
| [Engine](framework/engine/server.rt) | The [main guarantee](framework/engine/proofs/Guarantee.antt) constrains writes while running and accounts for accepted clients at exit. [Observation](framework/engine/specs/Observation.antt) and [Projection](framework/engine/specs/Projection.antt) connect a write and a client's terminal history to the caller law under the [stated premises](CONTRACT.md#what-the-engine-proof-establishes). | Authenticate the assets and discharge the native and host premises. Establish the physical driver and host premises of [Fulfillment](framework/engine/proofs/Fulfillment.antt), including coverage of actual executions. |
| [Request interpretation](framework/engine/specs/Profile.antt) | The table and model determine the chat contract. Under the table conditions, the HTTP, JSON and prompt decisions agree with one total parser, including the context limit. | Authenticate the table, tokenizer and template against the model pin. |
| [Table loading](library/text/tables.rt) | The [startup check](library/text/validate.rt) accepts exactly the expected length, header and [data conditions](framework/engine/specs/Validation.antt). It runs before initialization of the model. | A structurally valid table can contain different token values. Check the digest and keep the exact bytes pinned. |
| [Tokenizer table lookup](framework/engine/specs/Lookup.antt) | On strictly ordered keys, every implementation satisfying `Found` gives the same value or absence. The [default](library/text/search.rt) uses binary search. | Check the whole image containing the chosen implementation. |
| [Detokenization](framework/engine/specs/Detokenize.antt) | Every successful incremental step agrees with the stop decision and final text computed from the token prefix and table. This includes split UTF-8, replacement, end tokens and a stop spanning tokens. | Establish the exact table identity. |
| [Scheduling](framework/engine/specs/Schedule.antt) | Queued clients reach the head within 16 turns. Responsive clients settle and free a slot for the next accept attempt. Each admitted client keeps its own [state](framework/engine/specs/Ownership.antt) until the last turn. | Relate a continuing physical execution to the schedule and establish the environmental progress assumptions. |
| [Callable](framework/vendor/CALLABLE.md) | The worker's [provider](framework/vendor/provider.rt) has three foreign functions with no assumed result. | The callable's answers, its effects and the host need independent trust. [Lookahead](framework/engine/specs/Lookahead.antt) proves that an answer is used only for the tokens it was computed from. |

## EVOLVE integration

The [component build](framework/tools/component) uses the EVOLVE revision and content digest in [one pin](framework/selection/evolve). It searches EVOLVE's shared library and the [application packages](library/programs) together. Every directory `framework/selection/NAME` is one selection: a problem, the steps taken, the packages relied on and the resulting plan. The build realizes it as the function `selected_NAME`, so another selection takes a directory and the code that calls it. No host process, search or serialization between tools is needed on a request.

### The reply

[Its problem](framework/selection/reply/problem) asks for a term. The [worker](library/response.rt) calls the program through [a total Rattle function](library/reply/src/lib.rt).


* The [reply package](library/programs) gives `reply` the meaning of the full HTTP success response for a JSON body, and `head` that of everything before the body. Each has a total implementation. [The caller proof](library/reply/proofs/Lib.antt) shows that the selected program returns the original encoding.
* `expose` states that a reply is its head joined to its body, with the join of EVOLVE's shared `text` package. A selection can therefore build the two parts separately and use any other knowledge about joining.
* `reuse` states that two bodies of the same length have the same head. With `expose`, a head built for one body completes the reply of the other.

### The plan

[Its problem](framework/selection/plan/problem) asks for a property and not for a term. Plans are not equal to each other. `Answers view choice` holds of any choice, since the lookahead bounds whatever it gets, so the only obligation is to return one for every view without a panic. Both are sequences of 32-bit words, passed to the program as they are.

| Words | Meaning |
| --- | --- |
| View | The number of modes, the most tokens the callable draws by itself, the most guesses the drafter gives and the line that needs an answer. Then for each line the tokens not yet computed, or zero if it needs none or waits. They are counted from the history that the line starts from. |
| Choice | The mode. Then for each line one more than the tokens to draw, or zero to leave it out, and the guesses to ask for. Missing words count as zero. The line that needs an answer always takes part. |

The default plan takes the lines in order. Its parameters are how many tokens to `draw`, how many to `guess` and the `room` for new tokens in one step. The selection draws none, asks for at most four guesses and sets no limit on room.

To try another plan, write a package `mine` with `(use batching)`, a `(mean plan () (fn batching.View batching.Choice))`, an `impl` of it and the statement `(know fits ((view batching.View)) () ((batching.Answers view (plan view))))`. Nothing else has to mention it.

```bash
export EVOLVE_SDK_DIR=$RATTLE_SDK EVOLVE_HOME=$(mktemp -d)
S=framework/selection/plan
evolve() { "$EVOLVE_ROOT/evolve" -L library/programs "$@"; }
evolve admit mine
echo '(ask sufficient (batching.Answers view choice))' | evolve session -p $S/problem
printf '(log\n  (bind choice (mine.plan view)))\n' > steps
evolve pin -p $S/problem -l steps saved
evolve ask -p $S/problem -l steps plan > saved/plan
rm -r $S && mv saved $S
framework/tools/check-engine
```

`sufficient` lists every plan that the library knows, with the parameters that each opens. To search over parameters, add them to `params` in a copy of the problem, bind `choice` to the plan with their names in it, and `restrict` each by the property that the package gives it. `domain` then lists the joint values, and `restrict` and `bind` narrow them. Save the final selection with the original problem and the values written into the plan.

### Shared histories

Before each plan, [another selection](framework/selection/share/problem) decides which history each line starts from. It is asked for by the property `Answers view choice` of the package `sharing`, which again holds of any choice: the lookahead computes every overlap itself, and the line that needs an answer waits for at most one step.

| Words | Meaning |
| --- | --- |
| View | The number of lines, `n`, and the line that needs an answer. Then for each line: the tokens it still needs, how many of its wanted tokens it already holds, `n` words for how many each line holds, and `n` words for how long a prefix it wants in common with each line. The last two groups are zero for a line that needs fewer than two tokens. A line may still hold the history of a finished request. |
| Choice | For each line, zero to start from its own history, `1 + j` to start from line `j`, or any greater number than `n` to wait. Missing words count as zero. |

The default policy, `prefix_sharing.share gain wait view`, borrows a history that saves at least `gain` tokens and waits for an earlier line that will save at least `wait` more. The selection uses 16 and 64.

### Compare candidates

A candidate is a folder with a log for each selection that it changes, such as `few/plan.log`. With `CANDIDATES` set to the folder that holds them, `check-engine` also builds a worker for each in `candidates/NAME`. It proves only the exchanged programs and reuses the engine's proof, and the final check covers the whole worker as usual.

```bash
mkdir -p build/candidates/undrafted
printf '(log\n  (bind choice (fixed_plan.plan 0 0 4294967295 view)))\n' > build/candidates/undrafted/plan.log
SERVE_CONFIG=configs/qwen3-cpu-metered.json CANDIDATES=build/candidates framework/tools/check-engine
./measure $RUN_RESULTS_DIR/candidates/undrafted configs/qwen3-cpu-metered.json workloads/distinct.jsonl
```

[measure](measure) can also [talk to another server](workloads/README.md#compare-with-another-server). It sends the requests of a [workload](workloads) at their times and prints the time to the first content, the steps and tokens that the callable was asked for, and a digest of all replies. The [meter](callables/meter) counts, so the configuration has to name it. A policy may change every number except the digest. If the callable's arithmetic depends on the batch, the digest can change too. Compare tokens and steps before times, which vary with the load on the machine.

### The boundary

EVOLVE realizes, records, rebuilds, activates and rolls back finite programs from bytes to bytes. The full worker also needs long-lived TCP and control descriptors, the model stream, native linkage, current generation authority and resources through physical retirement. See [the boundary](CONTRACT.md#greedy-selection).

## Reproduce the checks

Work from the repository root. Set absolute paths for the protected inputs. Use a private working directory for disposable compiler files and a fresh `RUN_RESULTS_DIR` for each retained run. On a managed host supply the variables to the runner, which creates the output and temporary directories.

1. Run `framework/tools/lint`. The same structural checks run before compilation.
2. Set `RATTLE_SDK` to the audited release bundle for revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`. If the layout files are missing, set `RATTLE_SOURCE` to that source tree and run `framework/tools/layouts`. It compares all seven contracts with the release and checks the layout digests.
3. Set `RATTLE_LAYOUTS` to those outputs and run `framework/tools/law` for the independent law.
4. Set `EVOLVE_ROOT` to the unpacked `git archive` of the [pinned EVOLVE revision](framework/selection/evolve) and nothing else. The build hashes every file of its private copy and uses a fresh EVOLVE home.
5. Keep `RATTLE_SDK` and `RATTLE_LAYOUTS` set. Supply `SERVE_CONFIG`, `NORMALIZATION_TABLES` (the pinned tables.rs) and `ASSET_PYTHON` (CPython 3.14).
6. Run `framework/tools/check-engine`. It keeps each realized program with its sources and `record` of hashes in `component/`, the selections it replayed in `selection/`, the checked worker in `offline.verdict`, and a list of identifiers, dependencies and imported assumptions. It starts no server. A changed package, selection or plan stops the build. `evolve rebuild` proves a kept program again from its own sources.

### Worker interface

The [driver](framework/engine/main.rt) reads `tokens.bin`, `callable.conf` and a six-byte `case` file. Three little-endian unsigned 16-bit integers specify the loopback port, accept quota and maximum bytes per write. A positive quota runs a bounded case. The port and write size must be positive. Keep descriptors 1 and 2 open and ignore SIGPIPE in the host. A bounded run binds and listens on its own loopback socket.

Zero quota selects a continuing worker. The host keeps a stable listening socket for the endpoint. Every staged generation inherits its own duplicate. The host is responsible for authenticating the process, preserving descriptor identity and flags and providing capacity through drain.

1. Supply descriptor 3 as the blocking worker end of a private unnamed Unix `SOCK_SEQPACKET` socket pair. Supply descriptor 4 as a nonblocking IPv4 TCP listener on `127.0.0.1` at the configured port. Use the exact read/write flags described in [Control](framework/engine/specs/Control.antt).
2. Wait on the control socket for a single byte `01` after initialization and descriptor checks, including TCP listening state. No request is accepted before the host sends exactly one packet consisting of byte `02`.
3. To withdraw an active worker, call `shutdown(SHUT_WR)` on the host control socket and keep reading it. A final racing accept can still belong to that worker. Wait for a single `03` before allowing a replacement to start accepting. EOF, a timeout and a fault are insufficient.
4. The old worker finishes accepted connections. Wait for exit and verify physical settlement before releasing its resources. It cannot be restarted through that control socket. Rollback stages a fresh generation. The worker also stops accepting at the largest unsigned 64-bit ordinal.

The [replacement contract](CONTRACT.md#computations-and-ownership) additionally requires independent authority, exact destination binding, overlap capacity, generation comparison and a lease covering every dependent effect. The handshake confers none of these rights. This revision accepts no production configuration.

| Exit code | Private run |
| --- | --- |
| 0 | Reached the accept limit or observed withdrawal and drained all clients. Individual requests may have failed or disconnected. |
| 2, 3, 5 | Failed to read exactly the tokenizer, callable or case file, respectively. |
| 4 | The tokenizer structure is invalid or the callable did not open. |
| 7 | Invalid case values, control fault, listener setup failure or fatal accept error. After admission, faults drain existing clients. |

[Contribution and review policy](CONTRIBUTING.md) · [Apache 2.0](LICENSE)
