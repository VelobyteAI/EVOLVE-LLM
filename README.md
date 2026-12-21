# EVOLVE-LLM

One [serving law](framework/law/specs/Serve.antt) for caller-defined inputs, outputs and obligations. The reference Rattle engine serves deterministic chat through a fixed in-process numerical callable on Linux x86-64-v3. It accepts one HTTP/1.1 request per loopback connection and supports JSON and server-sent events.

The worker runs in local qualification. [EVOLVE](framework/selection/evolve.sha256) resolves the JSON response component at build time. A deployment still requires an authenticated service binding, current permissions and a lease covering all worker effects. No production controller or automatic activation is enabled here.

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

Set `stream` to false for one JSON object with usage. Streaming renders the answer before sending any bytes, so it can return an HTTP error on a failed inference. It then sends a role event, one content delta per Unicode scalar, a finish event and a single `[DONE]`. This profile makes no first-token latency promise. Each worker holds up to two admitted requests and 16 accepted connections at once. Each profile fixes the context limit and permitted output budget. A fresh connection starts a new request.

| Worker profile | Native realization | Context | Default / maximum output |
| --- | --- | ---: | ---: |
| [Qwen/Qwen4-35B-A3B](framework/vendor/qwen4.json) | GGUF UD-IQ2_XS | 256 | 16 / 64 |
| [deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B](framework/vendor/deepseek.json) | GGUF Q8_0 | 1024 | 512 / 768 |
| [Qwen/Qwen3-0.6B](framework/vendor/qwen3.json) | BF16 weights, float32 CPU computation | 256 | 16 / 64 |

One worker owns an immutable model binding. Multiple workers can serve simultaneously on distinct endpoints. [Product](framework/law/specs/Product.antt) proves the rule for independent deployments indexed by any type. Shared resources require their joint obligations to be met. [The chat profile](CONTRACT.md#deterministic-chat-profile) defines marker handling, normalization, thinking channels, stopping and usage, including a budget exhausted before any visible answer.

## Which checks establish what

| Boundary | Checked statement | Remaining obligation |
| --- | --- | --- |
| [Application law](framework/law/specs/Serve.antt) | Every supported continuation is possible. Every run satisfies every prefix, joint authorization and eventual settlement under fairness. [Causal](framework/law/specs/Causal.antt) and [Product](framework/law/specs/Product.antt) provide constructions. | Fix the independent caller and deployment parameters, including the support and fairness domain. |
| [EVOLVE component](framework/tools/component) | EVOLVE admits the ordinary package, plans the [original problem](framework/selection/response.problem) and emits a checked executable. The worker links the very same `reply` library with its stronger effect and termination clauses. | Check the [plan](framework/selection/response.plan), [identities](framework/selection/response.sha256) and full worker. The filter's proof gives no permission to run a service. |
| [Engine](framework/engine/server.rt) | The [main guarantee](framework/engine/proofs/Guarantee.antt) constrains writes while running and accounts for accepted clients at exit. [Observation](framework/engine/specs/Observation.antt) and [Projection](framework/engine/specs/Projection.antt) connect a write and a client's terminal history to the caller law under the [stated premises](CONTRACT.md#what-the-engine-proof-establishes). | Authenticate the assets and discharge the native and host premises. Establish the physical driver and host premises of [Fulfillment](framework/engine/proofs/Fulfillment.antt), including coverage of actual executions. |
| [Request interpretation](framework/engine/specs/Profile.antt) | The table and model determine the chat contract. Under the table conditions, the HTTP, JSON and prompt decisions agree with one total parser, including the context limit. | Authenticate the table, tokenizer and template against the model pin. |
| [Table loading](library/text/tables.rt) | The [startup check](library/text/validate.rt) accepts exactly the expected length, header and [data conditions](framework/engine/specs/Validation.antt). It runs before initialization of the model. | A structurally valid table can contain different token values. Check the digest and keep the exact bytes pinned. |
| [Tokenizer table lookup](framework/engine/specs/Lookup.antt) | On strictly ordered keys, every implementation satisfying `Found` gives the same value or absence. The [default](library/text/search.rt) uses binary search. | Check the whole image containing the chosen implementation. |
| [Detokenization](framework/engine/specs/Detokenize.antt) | Every successful incremental step agrees with the stop decision and final text computed from the token prefix and table. This includes split UTF-8, replacement, end tokens and a stop spanning tokens. | Establish the exact table identity. |
| [Scheduling](framework/engine/specs/Schedule.antt) | Queued clients reach the head within 16 turns. Responsive clients settle and free a slot for the next accept attempt. Each admitted client keeps its own [state](framework/engine/specs/Ownership.antt) until the last turn. | Relate a continuing physical execution to the schedule and establish the environmental progress assumptions. |
| [Native computation](framework/vendor/GGUF.md) and [BF16](framework/vendor/QWEN.md) | The build checks model inputs, generated tables and the exact list of three foreign assumptions. The wrapper checks returned IDs. | The numerical law, native implementation and its effects, backend, linked image and host require independent trust. |

## EVOLVE integration

The [component build](framework/tools/component) uses EVOLVE revision `cd1e059ad7918eb074b8a78a825da77dd19ce810`. It combines the pinned engine and its complete library with the application's packages, rejects package name collisions and runs the unmodified `evolve check`, `ask` and `realize` commands in a private directory. EVOLVE checks each package and its binding in a linked witness program before use. The generated realization retains its exact crate sources and build order. Each model uses the same [response problem](framework/selection/response.problem).

* [reply](library/reply/package.evolve) defines the HTTP/1.1 success response to an already encoded JSON body. The [default plan](framework/selection/response.plan) calls `reply.frame`. The [worker](library/response.rt) calls the same total function directly, retaining the stronger proof about its effects. Its Rattle library, contracts and theorem come from the EVOLVE build. A changed plan or [identity](framework/selection/response.sha256) stops the build.
* [entity](library/entity/package.evolve) adds a conditional decomposition. A header built for a second body can be reused when the lengths agree. Discovery exposes the second body as a parameter and length equality as its premise. [The proof](library/entity/specs/Lib.antt) establishes exactly the same bytes.
* [headers](library/headers/package.evolve) proves that `entity.append` and EVOLVE's `text.join` [produce the same bytes](library/headers/specs/Lib.antt). After the length check, EVOLVE can also use its `text.join_copy` in a finite filter. The worker stays locked to the total `reply.frame`.

EVOLVE's generated program at this pin takes one byte vector on standard input and returns one byte vector. The worker needs a continuing execution contract, its checked native imports, model stream, descriptor rights, generation authorization and a release condition for the leased image. A generated filter only discharges its component obligation. See [the precise boundary](CONTRACT.md#greedy-selection). [Earlier registry and Cell proofs](CONTRACT.md#earlier-registry-and-cell-proofs) refer to a separate snapshot and play no part in startup.

## Reproduce the checks

Work from the repository root. Set absolute paths for the protected inputs. Use a private working directory for disposable compiler files and a fresh `RUN_RESULTS_DIR` for each retained run. On a managed host supply the variables to the runner, which creates the output and temporary directories.

1. Run `framework/tools/lint`. The same structural checks run before compilation.
2. Set `RATTLE_SDK` to the audited release bundle for revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`. If the layout files are missing, set `RATTLE_SOURCE` to that source tree and run `framework/tools/layouts`. It compares all seven contracts with the release and checks the layout digests.
3. Set `RATTLE_LAYOUTS` to those outputs and run `framework/tools/prove` for the independent law. The optional historical checks use the inputs in [the registry section](CONTRACT.md#earlier-registry-and-cell-proofs). Keep those variables unset for the current build.
4. Set `EVOLVE_SOURCE` to an immutable export of the [pinned files](framework/selection/evolve.sha256). Keep `RATTLE_SDK` and `RATTLE_LAYOUTS` set. Supply `MODEL_PROFILE` (the protected JSON file above), `MODEL_SNAPSHOT` (the pinned model assets), `NORMALIZATION_TABLES` (the pinned tables.rs), `ASSET_PYTHON` (CPython 3.14) and `OFFLINE_DRIVER` (the private, hash-checked main.rt). For GGUF, build the static library with `framework/tools/gguf-sdk` and supply `GGUF_SDK` as described in the [native contract](framework/vendor/GGUF.md). Run `framework/tools/check-engine`. It verifies the component, checks the full Rattle theorem and conditional verdict, and records the image and dependency hashes. It preserves EVOLVE’s output in `component/`, including its `record` and the finite `response.run` filter. Python prepares immutable build inputs only. The tool starts no server.

### Worker interface

The private driver reads `tokens.bin` and either `descriptor.bin` for GGUF or `model.safetensors` for BF16. It initializes both states, then reads a six-byte `case` file. Three little-endian unsigned 16-bit integers specify the loopback port, accept quota and maximum bytes per write. A positive quota runs a bounded case. The port and write size must be positive. For GGUF, supply descriptor 0 with the exact raw parts in order followed by EOF as specified in the [native contract](framework/vendor/GGUF.md). Keep descriptors 1 and 2 open and ignore SIGPIPE in the host. A bounded run binds and listens on its own loopback socket.

Zero quota selects a continuing worker. The host keeps a stable listening socket for the endpoint. Every staged generation inherits its own duplicate. The host is responsible for authenticating the process, preserving descriptor identity and flags and providing capacity through drain.

1. Supply descriptor 3 as the blocking worker end of a private unnamed Unix `SOCK_SEQPACKET` socket pair. Supply descriptor 4 as a nonblocking IPv4 TCP listener on `127.0.0.1` at the configured port. Use the exact read/write flags described in [Control](framework/engine/specs/Control.antt).
2. Wait on the control socket for a single byte `01` after initialization and descriptor checks, including TCP listening state. No request is accepted before the host sends exactly one packet consisting of byte `02`.
3. To withdraw an active worker, call `shutdown(SHUT_WR)` on the host control socket and keep reading it. A final racing accept can still belong to that worker. Wait for a single `03` before allowing a replacement to start accepting. EOF, a timeout and a fault are insufficient.
4. The old worker finishes accepted connections. Wait for exit and verify physical settlement before releasing its resources. It cannot be restarted through that control socket. Rollback stages a fresh generation. The worker also stops accepting at the largest unsigned 64-bit ordinal.

The [replacement contract](CONTRACT.md#computations-and-ownership) additionally requires independent authority, exact destination binding, overlap capacity, generation comparison and a lease covering every dependent effect. The handshake confers none of these rights. This revision accepts no production configuration.

| Exit code | Private run |
| --- | --- |
| 0 | Reached the accept limit or observed withdrawal and drained all clients. Individual requests may have failed or disconnected. |
| 2, 3, 5 | Failed to read exactly the tokenizer, model descriptor or BF16 file, or case file, respectively. |
| 4 | Tokenizer structure or model initialization failed, including an invalid GGUF stream. |
| 7 | Invalid case values, control fault, listener setup failure or fatal accept error. After admission, faults drain existing clients. |

[Contribution and review policy](CONTRIBUTING.md) · [Apache 2.0](LICENSE)
