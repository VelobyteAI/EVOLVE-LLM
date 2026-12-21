# EVOLVE-LLM

One [serving law](framework/law/specs/Serve.antt) for caller-defined inputs, outputs and obligations. The reference Rattle engine serves deterministic chat through a fixed in-process numerical callable on Linux x86-64-v3. It accepts one HTTP/1.1 request per loopback connection and supports JSON and server-sent events.

The engine can be exercised privately. The [greedy selector](framework/dispatch/src/lib.rt) uses EVOLVE's registry to bind the first eligible complete implementation for a caller's law. Deployment requires authenticated installation history, current evidence, the exact pinned image and a checked serving package. A test run cannot grant those rights.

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
| [Registry selection](framework/dispatch/src/lib.rt) | [Complete](framework/dispatch/specs/Resolution.antt) proves selection succeeds exactly when a legal entry exists under EVOLVE's history and evidence conditions. [Restore](framework/dispatch/specs/Restore.antt) matches the ordered snapshot, entry, context and image, then binds again. | The installer supplies the reviewed snapshot. The operator supplies fresh evidence and retains the actual image. |
| [Application](framework/dispatch/specs/Serving.antt) | Strengthens EVOLVE's entry conclusion with interactive fulfillment for the requested law. For a selected callable entry it preserves the original conclusion and finite refinement, including the host transport relation. | Establish the strengthened review history, capability and correspondence to actual executions of the leased image. |
| [Command bytes](framework/dispatch/specs/Commands.antt) | EVOLVE's `Processed` relation gives the typed admission, query and binding results on their valid encodings. A refused bind returns a zero byte with status zero. | Authenticate the inputs independently and check both the response and the processing status. |
| [Cell selection](framework/selection/src/lib.rt) | Stage admits, queries and freezes the resulting store. Lower queries and binds against one store. Restore loads and uses lower. [Packet](framework/selection/specs/Packet.antt) gives an encoding witness and [Greedy](framework/selection/specs/Predicates.antt) covers the fixed site and environment under its premises. | A serving Origin, Cell, codec, approved default, policy and installed artifact. A partial query cannot establish absence. |
| [Lookup client](framework/lookup/src/lib.rt) | Calls EVOLVE’s public session. [Each decision](framework/lookup/specs/Decision.antt) is checked against the current store. An unrestricted miss on a full query excludes every permitted choice in scope. Successful invocation gives the selected plan and an observed result on the actual input. | The mounted choices and the computation are specific to the lookup provider. |
| [Serving bridge](framework/selection/specs/Serving.antt) | Exact binding, receptiveness and a faithful presentation give application fulfillment. [Drain](framework/selection/specs/Drain.antt) preserves the observable prefix across a pinned history without migration. | Supply the concrete presentation, physical trace, local qualifications, admission and lifecycle transitions. |
| [Engine](framework/engine/server.rt) | The [main guarantee](framework/engine/proofs/Guarantee.antt) constrains writes while running and accounts for accepted clients at exit. [Observation](framework/engine/specs/Observation.antt) and [Projection](framework/engine/specs/Projection.antt) connect a write and a client's terminal history to the caller law under the [stated premises](CONTRACT.md#what-the-engine-proof-establishes). | Authenticate the assets and discharge the native and host premises. Establish the physical driver and host premises of [Fulfillment](framework/engine/proofs/Fulfillment.antt), including coverage of actual executions. |
| [Request interpretation](framework/engine/specs/Profile.antt) | The table and model determine the chat contract. Under the table conditions, the HTTP, JSON and prompt decisions agree with one total parser, including the context limit. | Authenticate the table, tokenizer and template against the model pin. |
| [Table loading](library/text/tables.rt) | The [startup check](library/text/validate.rt) accepts exactly the expected length, header and [data conditions](framework/engine/specs/Validation.antt). It runs before initialization of the model. | A structurally valid table can contain different token values. Check the digest and keep the exact bytes pinned. |
| [Tokenizer table lookup](framework/engine/specs/Lookup.antt) | On strictly ordered keys, every implementation satisfying `Found` gives the same value or absence. The [default](library/text/search.rt) uses binary search. | Check the whole image containing the chosen implementation. |
| [Detokenization](framework/engine/specs/Detokenize.antt) | Every successful incremental step agrees with the stop decision and final text computed from the token prefix and table. This includes split UTF-8, replacement, end tokens and a stop spanning tokens. | Establish the exact table identity. |
| [Scheduling](framework/engine/specs/Schedule.antt) | Queued clients reach the head within 16 turns. Responsive clients settle and free a slot for the next accept attempt. Each admitted client keeps its own [state](framework/engine/specs/Ownership.antt) until the last turn. | Relate a continuing physical execution to the schedule and establish the environmental progress assumptions. |
| [Native computation](framework/vendor/GGUF.md) and [BF16](framework/vendor/QWEN.md) | The build checks model inputs, generated tables and the exact list of three foreign assumptions. The wrapper checks returned IDs. | The numerical law, native implementation and its effects, backend, linked image and host require independent trust. |

The [registry](framework/selection/registry.sha256), [Cell contract](framework/selection/cell.sha256) and [provider](framework/selection/provider.sha256) come from EVOLVE revision `81f9495ceb49128f237e6342c6e492762cf5b6ab`. Each query returns the complete ordered list for a law. The [selector](CONTRACT.md#greedy-selection) tries each whole entry against the same current facts. [Staging](framework/dispatch/specs/Staging.antt) preserves earlier entries. Reusing one requires current evidence and a fresh binding.

The registry and Cell results concern that revision. The separate EVOLVE development revision `1654bbc5d11821d97bcc2117e8c5963915e2db28` replaces the prototype with generic terms, derivation and discovery. Its `offers` function returns matching sites, parameters and premise judgments. A discovered term cannot establish execution authority or destination binding. No state or permission transfers between revisions.

At the registry pin the protected EVOLVE installer accepts the archive lookup and registry binding workloads. Both have a finite byte interface. The operator seals the selected image for each invocation. A [replacement registry reader](framework/dispatch/specs/Commands.antt) needs its own authorized selection in the same snapshot and generation. The [linear table search](library/implementations/linear/src/search.rt) is a module for the tokenizer caller. It can be checked with the same contract as the default. Neither the table caller nor the HTTP service is in that installer policy. A separate review must establish the caller, package qualification, startup and lease through the last effect before activation.

The separate Cell proofs cover providers with paged discovery. The query completion bit and pin are preserved separately. A saved packet names its original request and snapshot. Successful binding requires that snapshot to be current. [After an addition](framework/selection/specs/Staging.antt), the old bytes must fail and a fresh encoding exists for the earlier authorized artifact in the same environment. Obtaining those bytes at runtime requires the provider's encoder. Staging never activates an implementation. Deterministic token selection is a separate model setting.

The [pinned provider](framework/selection/provider.sha256) implements `Origin`, `Physical` and `Native`. Its session uses EVOLVE’s generic `OrdinaryCell` for admission, discovery and binding. [The lookup client](CONTRACT.md#cell-and-lookup) calls `session::process_stream` and uses EVOLVE’s proof of the selected candidate. Its caller observes a lookup result and declares no outstanding obligations. A fair supported chat arrival incurs a finish obligation in [Serve.Due](framework/law/specs/Serve.antt). The lookup caller cannot meet [Presentation.owed](framework/selection/specs/Serving.antt) for such an arrival on a matching run. A lookup pin would therefore give no authority to run this server.

The generic selection calls follow the upstream allocation allowance. It covers allocator effects and permits an abort on heap exhaustion. Reserve sufficient storage for each execution. The native calls must honor the protected ABI, including synchronous settlement and retirement.

## Reproduce the checks

Work from the repository root. Set absolute paths for the protected inputs. Use a private working directory for disposable compiler files and a fresh `RUN_RESULTS_DIR` for each retained run. On a managed host supply the variables to the runner, which creates the output and temporary directories.

1. Run `framework/tools/lint`. The same structural checks run before compilation.
2. Set `RATTLE_SDK` to the audited release bundle for revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`. If the layout files are missing, set `RATTLE_SOURCE` to that source tree and run `framework/tools/layouts`. It compares all seven contracts with the release and checks the layout digests.
3. Set `RATTLE_LAYOUTS` to those outputs and run `framework/tools/prove` for the independent law. Set `EVOLVE_REGISTRY` to the pinned EVOLVE `framework/registry` directory to check the general selector and EVOLVE's Realization, Wire, Continuity, Capacity, Publication and Substitution modules. To include the Cell proofs, set `EVOLVE_CELL` to the exact [contract snapshot](framework/selection/cell.sha256) and `EVOLVE_ACTIVATION` to the pinned external Activation.antt reference. To check the provider, generic selection and lookup client together, additionally set `EVOLVE_PROVIDER` to the pinned [library snapshot](framework/selection/provider.sha256). The tool verifies the selected inputs in a private directory and records the combined Cell source list in `assembled.sha256`. With a provider it checks this list against the official lookup build. The caller law, serving engine and selector use the same SDK and code generation interfaces as EVOLVE’s registry and Cell. Recheck the linked verdict whenever these inputs change. A library typing result alone cannot show that the linked proofs agree on their interfaces. The external sources remain read-only. The activation module is a separate frozen proof input.
4. Keep `RATTLE_SDK` and `RATTLE_LAYOUTS` set. Supply `MODEL_PROFILE` (the protected JSON file above), `MODEL_SNAPSHOT` (the pinned model assets), `NORMALIZATION_TABLES` (the pinned tables.rs), `ASSET_PYTHON` (CPython 3.14) and `OFFLINE_DRIVER` (the private, hash-checked main.rt). For GGUF, build the static library with `framework/tools/gguf-sdk` and supply `GGUF_SDK` as described in the [native contract](framework/vendor/GGUF.md). Run `framework/tools/check-engine`. It builds and checks the Rattle theorem, native image and verdict, and records executable and dependency hashes. Python prepares immutable build inputs only. The tool starts no server.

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
