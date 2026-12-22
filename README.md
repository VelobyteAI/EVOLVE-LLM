# EVOLVE-LLM

One [serving law](framework/law/specs/Serve.antt) for caller-defined inputs, outputs and obligations. The reference Rattle engine serves deterministic chat through a fixed in-process numerical callable on Linux x86-64-v3. It accepts one HTTP/1.1 request per loopback connection and supports JSON and server-sent events.

The worker runs in local qualification. [EVOLVE](framework/selection/evolve) selects and proves the replaceable components at build time. The model is a [callable](framework/vendor/CALLABLE.md): any library with three functions. No production controller or automatic activation is enabled here.

## Request contract

Read [the caller law](CONTRACT.md) first. For every permitted continuation, the bound program must be able to receive it. Every execution must preserve legal response prefixes, resource ownership and generation. A supported request with capacity must run. Every obligation must settle under the stated environmental assumptions.

For a private test already listening on a reserved port, send one user message. The example consumes one of the configured connections.

```bash
jq -nc --arg content "$PROMPT" '{
  model: "Qwen/Qwen4-35B-A3B",
  messages: [{role: "user", content: $content}],
  max_tokens: 16, temperature: 0, stream: true
}' | curl --noproxy '*' --no-buffer --silent --show-error \
    -H 'Content-Type: application/json' --data-binary @- \
    "http://127.0.0.1:${PORT:?}/v1/chat/completions"
```

Set `stream` to false for one JSON object with usage. Streaming renders the answer before sending any bytes, so it can return an HTTP error on a failed inference. It then sends a role event, one content delta per Unicode scalar, a finish event and a single `[DONE]`. This profile makes no first-token latency promise. The configuration fixes the limits. A fresh connection starts a new request.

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
| `callable` | The library to load and the settings to pass to it |
| `drafter` | Optional. A second callable whose guesses are added to a step. Wrong ones are discarded. |

The [lookahead](library/lookahead.rt) asks the callable for the next tokens of every live request in one step. The [plan](library/plan.rt) decides which requests take part, in which of the callable's modes and how far ahead. It is a pure function and can choose anything: an answer is used only for exactly the tokens it was computed from.

One worker owns an immutable model binding. Multiple workers can serve simultaneously on distinct endpoints. [Product](framework/law/specs/Product.antt) proves the rule for independent deployments indexed by any type. Shared resources require their joint obligations to be met. [The chat profile](CONTRACT.md#deterministic-chat-profile) defines marker handling, normalization, thinking channels, stopping and usage, including a budget exhausted before any visible answer.

## Which checks establish what

| Boundary | Checked statement | Remaining obligation |
| --- | --- | --- |
| [Application law](framework/law/specs/Serve.antt) | Every supported continuation is possible. Every run satisfies every prefix, joint authorization and eventual settlement under fairness. [Caller](framework/engine/specs/Caller.antt) derives the whole chat law for a continuing run of the worker. [Causal](framework/law/specs/Causal.antt) and [Product](framework/law/specs/Product.antt) provide constructions. | Fix the independent caller and deployment parameters, including the support and fairness domain. |
| [EVOLVE component](framework/tools/component) | EVOLVE proves the [application packages](library/programs), replays the [saved selection](framework/selection/response) and realizes its program for every body, with a promise to end without a panic. The worker links the same bodies, proved again under an allocation-only bound. | The saved selection constrains this component. It cannot authorize the native worker. |
| [Engine](framework/engine/server.rt) | The [main guarantee](framework/engine/proofs/Guarantee.antt) constrains writes while running and accounts for accepted clients at exit. [Observation](framework/engine/specs/Observation.antt) and [Projection](framework/engine/specs/Projection.antt) connect a write and a client's terminal history to the caller law under the [stated premises](CONTRACT.md#what-the-engine-proof-establishes). | Authenticate the assets and discharge the native and host premises. Establish the physical driver and host premises of [Fulfillment](framework/engine/proofs/Fulfillment.antt), including coverage of actual executions. |
| [Request interpretation](framework/engine/specs/Profile.antt) | The table and model determine the chat contract. Under the table conditions, the HTTP, JSON and prompt decisions agree with one total parser, including the context limit. | Authenticate the table, tokenizer and template against the model pin. |
| [Table loading](library/text/tables.rt) | The [startup check](library/text/validate.rt) accepts exactly the expected length, header and [data conditions](framework/engine/specs/Validation.antt). It runs before initialization of the model. | A structurally valid table can contain different token values. Check the digest and keep the exact bytes pinned. |
| [Tokenizer table lookup](framework/engine/specs/Lookup.antt) | On strictly ordered keys, every implementation satisfying `Found` gives the same value or absence. The [default](library/text/search.rt) uses binary search. | Check the whole image containing the chosen implementation. |
| [Detokenization](framework/engine/specs/Detokenize.antt) | Every successful incremental step agrees with the stop decision and final text computed from the token prefix and table. This includes split UTF-8, replacement, end tokens and a stop spanning tokens. | Establish the exact table identity. |
| [Scheduling](framework/engine/specs/Schedule.antt) | Queued clients reach the head within 16 turns. Responsive clients settle and free a slot for the next accept attempt. Each admitted client keeps its own [state](framework/engine/specs/Ownership.antt) until the last turn. | Relate a continuing physical execution to the schedule and establish the environmental progress assumptions. |
| [Callable](framework/vendor/CALLABLE.md) | The worker's [provider](framework/vendor/provider.rt) has three foreign functions with no assumed result. | The callable's answers, its effects and the host need independent trust. That the lookahead matches answers to tokens is checked by its code and not yet stated as a theorem. |

## EVOLVE integration

The [component build](framework/tools/component) uses the EVOLVE revision and content digest in [one pin](framework/selection/evolve). It searches EVOLVE's shared library and the [application packages](library/programs) together. The same [problem](framework/selection/response/problem) serves every model. The [worker](library/response.rt) calls the selected program through [a total Rattle function](library/reply/src/lib.rt). No host process, search or serialization between tools is needed on a request.

* The [reply package](library/programs) gives `reply` the meaning of the full HTTP success response for a JSON body, and `head` that of everything before the body. Each has a total implementation. [The caller proof](library/reply/proofs/Lib.antt) shows that the selected program returns the original encoding.
* `expose` states that a reply is its head joined to its body, with the join of EVOLVE's shared `text` package. A selection can therefore build the two parts separately and use any other knowledge about joining.
* `reuse` states that two bodies of the same length have the same head. With `expose`, a head built for one body completes the reply of the other.

EVOLVE realizes, records, rebuilds, activates and rolls back finite programs from bytes to bytes. The full worker also needs long-lived TCP and control descriptors, the model stream, native linkage, current generation authority and resources through physical retirement. See [the boundary](CONTRACT.md#greedy-selection).

## Reproduce the checks

Work from the repository root. Set absolute paths for the protected inputs. Use a private working directory for disposable compiler files and a fresh `RUN_RESULTS_DIR` for each retained run. On a managed host supply the variables to the runner, which creates the output and temporary directories.

1. Run `framework/tools/lint`. The same structural checks run before compilation.
2. Set `RATTLE_SDK` to the audited release bundle for revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`. If the layout files are missing, set `RATTLE_SOURCE` to that source tree and run `framework/tools/layouts`. It compares all seven contracts with the release and checks the layout digests.
3. Set `RATTLE_LAYOUTS` to those outputs and run `framework/tools/law` for the independent law.
4. Set `EVOLVE_ROOT` to the unpacked `git archive` of the [pinned EVOLVE revision](framework/selection/evolve) and nothing else. The build hashes every file of its private copy and uses a fresh EVOLVE home.
5. Keep `RATTLE_SDK` and `RATTLE_LAYOUTS` set. Supply `SERVE_CONFIG`, `NORMALIZATION_TABLES` (the pinned tables.rs) and `ASSET_PYTHON` (CPython 3.14).
6. Run `framework/tools/check-engine`. It keeps the realized program with its sources and `record` of hashes in `component/`, the selection it replayed in `selection/`, the checked worker in `offline.verdict`, and a list of identifiers, dependencies and imported assumptions. It starts no server. A changed package, selection or plan stops the build. `evolve rebuild` proves a kept `component/` again from its own sources.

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
