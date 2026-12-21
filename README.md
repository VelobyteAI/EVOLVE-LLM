# EVOLVE-LLM

A Rattle chat server with an AnTT request law. The first implementation serves **Qwen/Qwen3-0.6B** through a fixed, synchronous native callable on a Linux x86-64-v3 CPU. It accepts one HTTP/1.1 request per loopback connection. Both regular JSON and server-sent events are supported.

The engine can be exercised in a bounded private test. Deployment is pending an executable EVOLVE provider. This repository has no unchecked launcher, receipt generator, registry or alternative verifier.

## Request contract

Read [the caller law](CONTRACT.md) first. For every permitted continuation, the bound program must be able to receive it. Every execution must preserve legal response prefixes, resource ownership and generation. A supported request with capacity must run. Every obligation must settle under the stated environmental assumptions.

For a private test already listening on a reserved port, send one user message. The example consumes one of the configured connections.

```bash
jq -nc --arg content "$PROMPT" '{
  model: "Qwen/Qwen3-0.6B",
  messages: [{role: "user", content: $content}],
  max_tokens: 16, temperature: 0, stream: true
}' | curl --noproxy '*' --no-buffer --silent --show-error \
    -H 'Content-Type: application/json' --data-binary @- \
    "http://127.0.0.1:${PORT:?}/v1/chat/completions"
```

Set `stream` to false for one JSON object with usage. Streaming renders the answer before sending any bytes, so it can return an HTTP error on a failed inference. It then sends a role event, one content delta per Unicode scalar, a finish event and a single `[DONE]`. This profile makes no first-token latency promise. There are two simultaneous admissions, up to 16 accepted connections, 256 positions including the prompt and up to 64 generated tokens. A fresh connection starts a new request.

## Which checks establish what

| Boundary | Checked statement | Remaining obligation |
| --- | --- | --- |
| [Application law](framework/law/specs/Serve.antt) | [Consequences](framework/law/specs/Refinement.antt) include mandatory admission, terminal stability, byte conservation, composition and progress from decreasing work. | Fix the independent contract and deployment parameters and establish them for actual executions. |
| [Selection](framework/selection/src/lib.rt) | A prepared choice uses the same store for EVOLVE query and binding. [Packet](framework/selection/specs/Packet.antt) proves existence of a suitable encoding from an authorized, closed, mounted realization and a full query. [Greedy](framework/selection/specs/Predicates.antt) covers the fixed site and environment. | An actual Origin, Cell, codec, approved default, policy and executable pin. A partial query cannot establish absence. |
| [Serving bridge](framework/selection/specs/Serving.antt) | Exact binding, receptiveness and a faithful presentation give application fulfillment. [Drain](framework/selection/specs/Drain.antt) preserves the observable prefix across a pinned history without migration. | Supply the concrete presentation, physical trace, local qualifications, admission and lifecycle transitions. |
| [Engine](framework/engine/server.rt) | Conditional MIR checks cover the running [main guarantee](framework/engine/proofs/Guarantee.antt), pure termination, admission after preparation, route and slot conservation, model prefix checks, decoding, HTTP status and [short writes](framework/engine/specs/Transfer.antt). | The effect whitelist alone does not prove request semantics. A complete refinement of the raw protocol, tokenizer, rendering, scheduler and OS history to the application law remains open. |
| [Native computation](framework/vendor/QWEN.md) | The build verifies the input hashes, generated tables and exact list of two foreign assumptions. | The numerical law, native implementation, backend, linked image and host require independent trust. |

Greedy lowering selects one entire compatible realization for the declared input domain. The query completion bit and pin are preserved separately. A mathematical existence witness cannot serialize a packet at runtime. The prepared input will come from the actual EVOLVE provider. Deterministic token selection is a separate model setting.

## Reproduce the checks

Work from the repository root. Set absolute paths for the protected inputs. Use a private working directory for disposable compiler files and a fresh `RUN_RESULTS_DIR` for each retained run. On a managed host supply the variables to the runner, which creates the output and temporary directories.

1. Run `framework/tools/lint`. The same structural checks run before compilation.
2. Set `RATTLE_SDK` to the audited release bundle for revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`. If the layout files are missing, set `RATTLE_SOURCE` to that source tree and run `framework/tools/layouts`. It compares all seven contracts with the release and checks the layout digests.
3. Set `RATTLE_LAYOUTS` to those outputs and run `framework/tools/prove` for the independent law. To include selection, also set `EVOLVE_CELL` to the exact [source snapshot](framework/selection/cell.sha256) and `EVOLVE_ACTIVATION` to the pinned external Activation.antt reference. The checker reads these inputs without changing either source. The activation module is a separate frozen proof input.
4. To check the engine, supply `QWEN_SNAPSHOT`, `NORMALIZATION_TABLES` (the pinned tables.rs), `ASSET_PYTHON` (CPython 3.14) and `OFFLINE_DRIVER` (the private, hash-checked main.rt). Run `framework/tools/check-engine`. It verifies the SDK, builds the native image with GCC, checks the Rattle theorem and verdict, and records executable and dependency hashes. Python prepares immutable build inputs only. The tool starts no server.

Use the private replay instructions for exact local input locations, checked examples and qualification evidence. The private driver is limited to loopback, a positive finite connection count and a positive write limit. Its case file controls a test only. Real deployment must rebind the exact immutable executable, assumptions and assets on the destination through EVOLVE before initialization. There is no production configuration accepted in this revision.

[Contribution and review policy](CONTRIBUTING.md) · [Apache 2.0](LICENSE)
