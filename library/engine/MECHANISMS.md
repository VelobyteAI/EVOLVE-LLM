# Mechanisms to pick from

What vLLM and SGLang do to serve faster, and whether a package can do it here today. [How to add a package](README.md#add-a-half).

| State | Mechanisms |
| --- | --- |
| [Can be written now](#can-be-written-now) | 29: 10 covered, 11 in part, 8 open |
| [Needs something first](#needs-something-first) | 67 |
| [Out of scope](#out-of-scope): inside the model | 31 |

The states are our judgement of [the contract](serving), [`site`](site) and [the law](law) as they stand. Nobody has written most of these, so a proof may show otherwise. Rows that say "unsure" are the least certain. What packages cover was read from their code.

The sources were read on 2026-12-22, at vLLM `de6c57b` and SGLang `c23de43`, mostly in part and some only by file names. Many of the pull requests were still open then. Gains are left out, because nobody here has measured them.

## Can be written now

A back may choose which questions go into a call, from which stored text each starts, how much of a prompt to feed, how many tokens to draw, and which text to replace. It may have several calls in flight, but every package so far waits for one call before it starts the next.

**Time.** A component hears the time at every idle turn, but the connector tells it in whole seconds. A policy that waits for milliseconds has to count turns or calls, or the connector has to change.

| Mechanism | Where to read it | Covered by a package? |
| --- | --- | --- |
| Prefix cache by hashed blocks: a new request starts from the longest stored prefix | [vLLM `v1/core/block_pool.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/block_pool.py), [vLLM `v1/core/kv_cache_utils.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/kv_cache_utils.py) | In part: every back starts from the sequence with the longest common prefix, found by comparing texts. Nothing is hashed, and only as many texts are kept as there are seats. |
| Prefix cache as a radix tree: the same, with shared prefixes stored once | [SGLang `mem_cache/radix_cache.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/mem_cache/radix_cache.py) | In part, as above. No package keeps a tree. |
| Eviction order: which stored text to give up (least recent, least used, by cost) | [SGLang `mem_cache/evict_policy.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/mem_cache/evict_policy.py) | In part: `batched` goes round. `prefix_lru`, `full_policy`, `mega_policy` and `slot_pinned` take an empty sequence, then a duplicate, then the shortest. None looks at when a text was last used, `prefix_lru` included. |
| Sharing a new prompt inside one batch: compute the common part once | [SGLang #51432](https://github.com/sgl-project/sglang/pull/51432) | In part: `coalesced` and those like it do it over two calls. One call can't, since a source is read as it was before the call. Two calls in flight could, the second starting from the first. |
| Holding back identical prompts until the first is stored | [SGLang #49147](https://github.com/sgl-project/sglang/pull/49147), [vLLM #76665](https://github.com/vllm-project/vllm/pull/76665) | Yes: `coalesced`, `coalesce_skip`, `full_policy`, `mega_policy`, `piggyback_decode`, `slot_pinned` |
| Resuming a prefix comparison where it ended, not from the start | [SGLang #55871](https://github.com/sgl-project/sglang/pull/55871) | No. Every call compares every stored text again. |
| Skipping the lookup for a request that can't start anyway | [vLLM #75158](https://github.com/vllm-project/vllm/pull/75158) | In part: most backs stop at the first question that doesn't fit, but compare its text again at each call. The original skips lookups in storage. |
| Preemption by recomputing: stop a running request, give its sequence away, compute it again later | [vLLM `v1/core/sched/scheduler.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/sched/scheduler.py) | No |
| Choosing whom to preempt | [SGLang `managers/schedule_batch.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/schedule_batch.py), [SGLang #57939](https://github.com/sgl-project/sglang/pull/57939) | No |
| Continuous batching: requests join and leave between steps | [vLLM `v1/core/sched/scheduler.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/sched/scheduler.py), [SGLang `managers/scheduler.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/scheduler.py) | Yes: `batched` and all later backs, but not `back` or `lone` |
| Prefill in chunks, mixed with decoding | [vLLM `v1/core/sched/scheduler.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/sched/scheduler.py), [SGLang `managers/scheduler_components/prefill_admission.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/scheduler_components/prefill_admission.py) | In part: prompts and running requests share a call. No package splits a prompt, whatever its token budget. |
| Token budget for a call, by depth, time or load | [SGLang `managers/scheduler_components/dynamic_chunk_sizer.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/scheduler_components/dynamic_chunk_sizer.py), [vLLM #67811](https://github.com/vllm-project/vllm/pull/67811), [SGLang #57221](https://github.com/sgl-project/sglang/pull/57221) | In part: a fixed budget in `coalesced`, `coalesce_skip`, `full_policy` and `mega_policy`. A first entry that is too long goes anyway. |
| Delaying a prefill to gather more, or to spare running requests | [SGLang `managers/prefill_delayer.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/prefill_delayer.py), [vLLM `v1/core/sched/dp_prefill_hold.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/sched/dp_prefill_hold.py), [vLLM #67089](https://github.com/vllm-project/vllm/pull/67089) | No. See the note on time. |
| Waves: prefill and decoding take turns | [SGLang #59656](https://github.com/sgl-project/sglang/pull/59656) | In part: `prefill_iso` gives a long prompt a call of its own |
| Sharing a call between one long prefill and short ones | [SGLang #54949](https://github.com/sgl-project/sglang/pull/54949), [vLLM #65339](https://github.com/vllm-project/vllm/pull/65339) | In part: `piggyback_decode` allows one long prompt in a call and lets others past it. The prompt isn't split. |
| Queue order: longest prefix first, shortest prefill first, response ratio | [SGLang `managers/schedule_policies/policy.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/schedule_policies/policy.py), [vLLM `v1/core/sched/request_queue.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/sched/request_queue.py), [SGLang #60401](https://github.com/sgl-project/sglang/pull/60401), [vLLM #72396](https://github.com/vllm-project/vllm/pull/72396) | No. All take questions in order of arrival. `coalesce_skip` and `piggyback_decode` only let others past one that doesn't fit. |
| Looking through a window of waiting requests for those with the most cached | [vLLM `config/scheduler.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/config/scheduler.py), [vLLM #74251](https://github.com/vllm-project/vllm/pull/74251) | No |
| Refusing when overloaded (429) | [vLLM `v1/engine/admission_control.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/engine/admission_control.py), [vLLM #70174](https://github.com/vllm-project/vllm/pull/70174) | No: `front` never refuses. The contract allows it only for a request that arrives while at least as many are being served as there are seats. |
| Dropping the work of a client that left | [SGLang `managers/pending_abort_table.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/pending_abort_table.py) | Yes: `front` and all backs. A call under way still runs to its end. Cancelling by name, or before the request arrives, would be a client feature. |
| Several decode steps in one launch | [SGLang #58632](https://github.com/sgl-project/sglang/pull/58632) | Yes: every back but `lone` can have the callable draw several tokens in a call |
| Sending only what changed since the last step | [vLLM `v1/worker/gpu/states.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/worker/gpu/states.py), [vLLM `docs/design/model_runner_v2.md`](https://github.com/vllm-project/vllm/blob/de6c57b/docs/design/model_runner_v2.md) | Yes: an entry names a stored sequence and carries only the new tokens |
| Scheduler and cache in compiled code | [vLLM #40459](https://github.com/vllm-project/vllm/pull/40459), [vLLM #72882](https://github.com/vllm-project/vllm/pull/72882), [SGLang `rust/sglang-radix-tree`](https://github.com/sgl-project/sglang/tree/c23de43/rust/sglang-radix-tree) | Yes: all of it is compiled |
| Keeping the garbage collector from pausing the server | [SGLang `managers/scheduler_components/gc_controller.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/scheduler_components/gc_controller.py) | Yes: there is no garbage collector |
| Drawing or guessing fewer tokens when many requests run, or when guesses fail | [vLLM `config/speculative.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/config/speculative.py), [SGLang `speculative/adaptive_runtime_state.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/speculative/adaptive_runtime_state.py), [vLLM #74221](https://github.com/vllm-project/vllm/pull/74221), [SGLang #28045](https://github.com/sgl-project/sglang/pull/28045) | In part: `draw_scaled`, `full_policy` and `coalesced` draw less under load. `phase_draw` and `mega_policy` draw less if the last two tokens are new to the text. None learns from what was accepted, since a back isn't told. |
| Never guessing past the tokens still owed | [vLLM #73222](https://github.com/vllm-project/vllm/pull/73222) | Yes: every back caps its draw |
| Reusing the tokens of earlier turns when a conversation goes on | [vLLM #63361](https://github.com/vllm-project/vllm/pull/63361) | No: every prompt is tokenized from the start |
| Turning tokens into text as they come | [vLLM `v1/engine/detokenizer.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/engine/detokenizer.py), [SGLang `managers/incremental_detokenize.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/incremental_detokenize.py) | Yes: `talk` and `chat` |
| Streaming in groups of tokens | [vLLM `config/scheduler.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/config/scheduler.py) | In part: `front` writes the tokens of one draw together. Fewer, larger events would change the contract, which has an event for each character. |
| Finding stop strings as text arrives | [SGLang `sampling/stop_regex.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/sampling/stop_regex.py), [SGLang #59414](https://github.com/sgl-project/sglang/pull/59414) | Yes, for the one stop string a request may have. Patterns would be a client feature. |

## Needs something first

### Several answers for one entry

An entry on [the wire](site/specs/Layout.antt) always asks for one answer more than it draws. To check guesses in one pass, a back must read the answer at each guess. [CALLABLE.md](../../framework/vendor/CALLABLE.md) already allows that; `site` doesn't. A costly form can be written today, with one sequence and one entry for each guess.

| Mechanism | Where to read it | Remark |
| --- | --- | --- |
| Guessing the next tokens by looking them up in earlier text (n-gram, suffix tree, corpus), then checking | [vLLM `v1/worker/gpu/spec_decode/ngram`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/worker/gpu/spec_decode/ngram), [SGLang `speculative/ngram_worker.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/speculative/ngram_worker.py), [SGLang `speculative/external_corpus_manager.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/speculative/external_corpus_manager.py) | The lookup itself can live in a back |
| Trees of guesses: several continuations checked together | [SGLang `speculative/eagle_utils.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/speculative/eagle_utils.py), [vLLM #73225](https://github.com/vllm-project/vllm/pull/73225), [vLLM #71940](https://github.com/vllm-project/vllm/pull/71940) | Unsure: with a model that makes the tree, it lives inside the callable |

### A room that says more

A back may use only what its [`Room`](serving/src/lib.rt) says: the limits, the seats and the draws. The callable also offers modes and the naming of answers to come, and the connector takes a second callable. A back is told of none of these, so its proof can't use them.

| Mechanism | Where to read it | Remark |
| --- | --- | --- |
| Scheduling ahead: the next step names a token that isn't known yet | [vLLM `v1/core/sched/async_scheduler.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/sched/async_scheduler.py), [SGLang `managers/overlap_utils.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/overlap_utils.py) | The wire has it (`later`) |
| A deeper queue of steps in flight | [vLLM `config/scheduler.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/config/scheduler.py) | Several calls in flight are allowed today, for example for different requests. For one request the next step needs `later`. |
| A small draft model beside the large one | [vLLM `v1/worker/gpu/spec_decode/autoregressive`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/worker/gpu/spec_decode/autoregressive), [SGLang `speculative/standalone_worker_v2.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/speculative/standalone_worker_v2.py) | A second port. Also needs several answers for one entry, unless the callable holds both models. |

### Handles for saved prefixes

The engine can name only the sequences that requests run in, and start from a prefix of one. It would need to save a piece of state, move it, load it back, join pieces and forget them. A callable can keep such tiers privately today, but no back can plan with them.

| Mechanism | Where to read it | Remark |
| --- | --- | --- |
| Reusing text that now stands at another position | [vLLM #32785](https://github.com/vllm-project/vllm/pull/32785) | Blending inexact pieces also changes answers |
| Cutting old turns out of a long session | [vLLM #43374](https://github.com/vllm-project/vllm/pull/43374), [SGLang `session/attention_eviction.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/session/attention_eviction.py) | Changes answers |
| Compressing stored state for transfer | [vLLM #69441](https://github.com/vllm-project/vllm/pull/69441) | The lossy form changes answers |
| A tier in host memory | [vLLM `v1/simple_kv_offload`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/simple_kv_offload), [SGLang `managers/cache_controller.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/cache_controller.py) |  |
| Tiers on disk, in object stores or on remote machines | [vLLM `v1/kv_offload/tiering`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/kv_offload/tiering), [SGLang `mem_cache/storage`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/mem_cache/storage) | Storage can fail |
| A tier that holds only what the device gave up | [SGLang #59807](https://github.com/sgl-project/sglang/pull/59807), [SGLang #52682](https://github.com/sgl-project/sglang/pull/52682), [vLLM #76318](https://github.com/vllm-project/vllm/pull/76318) |  |
| Loading from storage while a request waits | [SGLang `mem_cache/storage_prefetch.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/mem_cache/storage_prefetch.py), [vLLM #70499](https://github.com/vllm-project/vllm/pull/70499) |  |
| Loading and saving while the model computes | [vLLM #75985](https://github.com/vllm-project/vllm/pull/75985), [vLLM #76091](https://github.com/vllm-project/vllm/pull/76091) |  |
| Joining loads of the same prefix | [vLLM #75929](https://github.com/vllm-project/vllm/pull/75929) |  |
| Recomputing only what failed to load | [vLLM #68140](https://github.com/vllm-project/vllm/pull/68140), [vLLM #68377](https://github.com/vllm-project/vllm/pull/68377) |  |

### The model's report of its room

The callable reports how many sequences it has. It doesn't report memory.

| Mechanism | Where to read it | Remark |
| --- | --- | --- |
| Admitting by free memory: whole prompt, a reserve, or predicted length | [vLLM `config/scheduler.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/config/scheduler.py), [SGLang `managers/scheduler_components/new_token_ratio_tracker.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/scheduler_components/new_token_ratio_tracker.py) |  |

### Settings to the model, or probabilities back

A call carries no settings, an answer is one token, and [the served contract](serving/specs/House.antt) takes the model's one next token as the only right one. The [law](law/specs/Choice.antt) allows a set of tokens and settings. How often each token comes is [open](law/OPEN.md). Most of these are client features too.

| Mechanism | Where to read it | Remark |
| --- | --- | --- |
| Rejection sampling: accept or redraw guesses so that the distribution stays | [vLLM `v1/worker/gpu/spec_decode/rejection_sampler.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/worker/gpu/spec_decode/rejection_sampler.py), [SGLang `speculative/verify_progress.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/speculative/verify_progress.py) |  |
| Relaxed acceptance: take guesses that are good enough | [vLLM `v1/worker/gpu/spec_decode/fly.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/worker/gpu/spec_decode/fly.py), [SGLang `speculative/dflash_utils.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/speculative/dflash_utils.py) | Also needs a client who agrees to other answers |
| Grammar masks: only tokens that a schema allows | [vLLM `v1/structured_output`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/structured_output), [SGLang `constrained`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/constrained) |  |
| Compiling grammars beside the engine | [vLLM `v1/structured_output`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/structured_output), [SGLang `constrained/grammar_manager.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/constrained/grammar_manager.py) |  |
| Filling masks in parallel | [vLLM #75071](https://github.com/vllm-project/vllm/pull/75071), [vLLM #76170](https://github.com/vllm-project/vllm/pull/76170), [SGLang #59722](https://github.com/sgl-project/sglang/pull/59722) |  |
| Computing scores only for allowed tokens | [vLLM #76885](https://github.com/vllm-project/vllm/pull/76885) |  |
| Sampling on the device: temperature, top-p, seeds | [vLLM `v1/worker/gpu/sample`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/worker/gpu/sample), [SGLang `layers/sampler.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/layers/sampler.py) |  |
| Custom changes to the scores | [vLLM `docs/features/custom_logitsprocs.md`](https://github.com/vllm-project/vllm/blob/de6c57b/docs/features/custom_logitsprocs.md), [SGLang `sampling/custom_logit_processor.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/sampling/custom_logit_processor.py) |  |
| Watermarks | [vLLM `v1/watermarking`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/watermarking), [SGLang `sampling/watermarking`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/sampling/watermarking) |  |
| Log-probabilities of tokens and prompts | [vLLM `logprobs.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/logprobs.py), [SGLang `layers/logprob_processor.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/layers/logprob_processor.py) |  |
| Beam search | [SGLang `beam_search/coordinator.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/beam_search/coordinator.py) |  |
| LoRA adapters: many variants of one model in a batch | [vLLM `lora`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/lora), [SGLang `lora/lora_overlap_loader.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/lora/lora_overlap_loader.py) | Also needs loading and evicting adapters |

### A client feature

[A request](json/src/lib.rt) has messages, a model, a budget, one stop string, `stream` and a temperature. A field for one of these changes what the client is promised, so it starts in `json`, `talk` and the law. The letters of [`packing`](packing/specs/Promise.antt) carry no hints to a back either.

| Mechanism | Where to read it | Remark |
| --- | --- | --- |
| Separate caches for clients that shouldn't learn of each other | [vLLM `v1/core/kv_cache_utils.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/kv_cache_utils.py) | A salt in the request |
| Keeping a session's text between its turns | [SGLang `mem_cache/unified_cache/session_ref_tracker.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/mem_cache/unified_cache/session_ref_tracker.py), [vLLM #66962](https://github.com/vllm-project/vllm/pull/66962) | A session name. Without one, a back can only guess from the text. |
| Hints on what to keep | [SGLang `managers/kv_hints.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/kv_hints.py), [vLLM #38514](https://github.com/vllm-project/vllm/pull/38514) | Only a title or short extract was read |
| Priorities, preemption by priority, reserved places | [vLLM `v1/core/sched/request_queue.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/sched/request_queue.py), [SGLang #58078](https://github.com/sgl-project/sglang/pull/58078) |  |
| Deadlines for waiting requests | [vLLM #71033](https://github.com/vllm-project/vllm/pull/71033) | A request that was accepted must be answered. Unsure: the contract may allow a late refusal if the house was full when the request came. |
| Predicted reply lengths as a hint | [SGLang #42915](https://github.com/sgl-project/sglang/issues/42915) | A proposal; only a title or short extract was read |
| Grammar as a source of guesses, and jumping over forced text | [vLLM #45400](https://github.com/vllm-project/vllm/pull/45400), [vLLM #74201](https://github.com/vllm-project/vllm/pull/74201), [SGLang #59064](https://github.com/sgl-project/sglang/pull/59064) | Also needs masks and several answers for one entry |
| Parsers for tool calls and reasoning | [vLLM `tool_parsers`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/tool_parsers), [vLLM `reasoning`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/reasoning), [SGLang `function_call`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/function_call), [SGLang `parser`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/parser) | `chat` can hide marked text already |
| Limits on thinking, and stops for repetition | [vLLM `v1/worker/gpu/sample/thinking_budget.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/worker/gpu/sample/thinking_budget.py), [vLLM `v1/core/sched/utils.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/sched/utils.py) | The contract permits no token that the model didn't choose |
| Several replies to one request | [vLLM `v1/engine/parallel_sampling.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/engine/parallel_sampling.py) | Useful only with sampling |
| Requests that arrive in parts, and sessions kept by the server | [SGLang `session/session_controller.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/session/session_controller.py), [SGLang `session/streaming_session.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/session/streaming_session.py) |  |

### Inputs or results that aren't tokens

A call takes tokens and gives the next token.

| Mechanism | Where to read it | Remark |
| --- | --- | --- |
| Images, audio and video, with caches for their encodings | [vLLM `v1/core/encoder_cache_manager.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/encoder_cache_manager.py), [SGLang `mem_cache/multimodal_cache.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/mem_cache/multimodal_cache.py) |  |
| Prompts given as embeddings | [vLLM `docs/features/prompt_embeds.md`](https://github.com/vllm-project/vllm/blob/de6c57b/docs/features/prompt_embeds.md) |  |
| Embeddings, rewards, scores and decisions as results | [vLLM `v1/pool`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/pool), [SGLang `layers/pooler.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/layers/pooler.py) |  |
| Block diffusion: a step rewrites a block of positions | [vLLM `v1/core/sched/diffusion_scheduler.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/sched/diffusion_scheduler.py), [SGLang `dllm`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/dllm) | Also another law, since a token no longer depends only on those before it |
| Hidden states and expert routes as results | [vLLM `distributed/aux_output_connector`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/distributed/aux_output_connector), [SGLang `state_capturer`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/state_capturer) |  |

### A change to the host or an operator's request

These belong to [the connector](../../framework/connect) or to whatever starts the worker. A part of the library sees events and answers them in one loop, without threads.

| Mechanism | Where to read it | Remark |
| --- | --- | --- |
| Sleeping until something happens, in place of polling | [vLLM #72330](https://github.com/vllm-project/vllm/pull/72330), [SGLang `managers/scheduler_components/idle_sleeper.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/scheduler_components/idle_sleeper.py) | In part: the connector waits up to 5 ms at a time. [What is missing](../../framework/connect/OPEN.md). |
| Pausing, resuming and draining | [SGLang `managers/scheduler_components/pause_state.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/scheduler_components/pause_state.py) | In part: the connector drains when it is told to stop |
| Tokenizing, detokenizing and HTTP in processes of their own | [vLLM `v1/engine/core_client.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/engine/core_client.py), [SGLang `managers/detokenizer_manager.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/detokenizer_manager.py), [SGLang `rust/sglang-server`](https://github.com/sgl-project/sglang/tree/c23de43/rust/sglang-server) |  |
| Tokenizing many or long texts in parallel | [SGLang `managers/async_dynamic_batch_tokenizer.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/async_dynamic_batch_tokenizer.py), [vLLM #75848](https://github.com/vllm-project/vllm/pull/75848) |  |
| Shared memory between processes | [vLLM `docs/design/shm_tensor_arena.md`](https://github.com/vllm-project/vllm/blob/de6c57b/docs/design/shm_tensor_arena.md) |  |
| Snapshots of a started engine | [vLLM `docs/features/initialized_snapshots.md`](https://github.com/vllm-project/vllm/blob/de6c57b/docs/features/initialized_snapshots.md), [SGLang `managers/scheduler_components/checkpoint_manager.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/scheduler_components/checkpoint_manager.py) |  |
| Sleep and wake: give up the device and take it back | [vLLM `docs/features/sleep_mode.md`](https://github.com/vllm-project/vllm/blob/de6c57b/docs/features/sleep_mode.md) |  |
| New weights while serving | [vLLM `distributed/weight_transfer`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/distributed/weight_transfer), [SGLang `managers/scheduler_components/weight_updater.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/scheduler_components/weight_updater.py) | Every stored text would need the version of its model |
| New code while serving | [SGLang `live_update/manager.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/live_update/manager.py) |  |

### Several machines or engines

The contract is about one engine and its callables on one host.

| Mechanism | Where to read it | Remark |
| --- | --- | --- |
| Reading state from another engine's device | [SGLang #49474](https://github.com/sgl-project/sglang/pull/49474), [vLLM #73282](https://github.com/vllm-project/vllm/pull/73282) |  |
| Guessing on an engine of its own | [SGLang `speculative/decoupled_spec_io.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/speculative/decoupled_spec_io.py), [SGLang #22520](https://github.com/sgl-project/sglang/pull/22520) |  |
| Prefill and decoding on separate engines, the decoder fetches | [vLLM `distributed/kv_transfer/kv_connector/v1/nixl`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/distributed/kv_transfer/kv_connector/v1/nixl), [SGLang `disaggregation/decode.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/disaggregation/decode.py) |  |
| The same, the prefill engine sends | [vLLM `docs/design/nixl_kv_push_connector.md`](https://github.com/vllm-project/vllm/blob/de6c57b/docs/design/nixl_kv_push_connector.md), [SGLang `disaggregation/prefill.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/disaggregation/prefill.py) |  |
| Leases on state that another engine still reads | [vLLM `distributed/kv_transfer/kv_connector/v1/nixl/base_scheduler.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/distributed/kv_transfer/kv_connector/v1/nixl/base_scheduler.py) |  |
| Changing an engine's role, moving running requests | [SGLang `disaggregation/role_switch.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/disaggregation/role_switch.py), [SGLang #57873](https://github.com/sgl-project/sglang/pull/57873) |  |
| Short prefills on the decoding engine | [SGLang #51166](https://github.com/sgl-project/sglang/pull/51166) |  |
| A separate engine for encoding images | [vLLM `distributed/ec_transfer`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/distributed/ec_transfer), [SGLang `disaggregation/encoder`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/disaggregation/encoder) |  |
| Attention and feed-forward layers on separate engines | [SGLang #45562](https://github.com/sgl-project/sglang/pull/45562) |  |
| Routing by cache, load or session | [SGLang `sgl-router/src/policies`](https://github.com/sgl-project/sglang/tree/c23de43/sgl-router/src/policies) |  |
| Engines for short and for long requests | [SGLang `sgl-router/ARCHITECTURE.md`](https://github.com/sgl-project/sglang/blob/c23de43/sgl-router/ARCHITECTURE.md) |  |
| Announcing what is cached and how busy an engine is | [vLLM `distributed/kv_events.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/distributed/kv_events.py), [SGLang `managers/load_snapshot.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/load_snapshot.py) |  |
| Several equal engines and a coordinator | [vLLM `v1/engine/coordinator.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/engine/coordinator.py), [SGLang `managers/data_parallel_controller.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/data_parallel_controller.py) |  |
| Adding and losing engines while serving | [vLLM `distributed/elastic_ep`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/distributed/elastic_ep), [vLLM `v1/fault_tolerance`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/fault_tolerance), [SGLang `elastic_ep`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/elastic_ep) |  |

## Out of scope

**Not wanted here.** Kernels, layers, attention, quantization, compiled graphs and everything else that happens inside the model's computation belong to whoever supplies the [callable](../../framework/vendor/CALLABLE.md). This project ends at that boundary: it decides what to ask of a model and when, and never how the model computes it. The list only shows what was left out.

A [callable](../../framework/vendor/CALLABLE.md) may do all of this today, and no package has to know. Its answers must depend on the text alone. A callable that guesses by itself offers the tokens as `draw`, and every back but `lone` uses them.

| Mechanism | Where to read it | Remark |
| --- | --- | --- |
| Paged KV memory | [vLLM `v1/core/kv_cache_manager.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/kv_cache_manager.py), [SGLang `mem_cache/allocator`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/mem_cache/allocator) |  |
| KV memory that grows | [vLLM `v1/worker/extensible_kv_cache.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/worker/extensible_kv_cache.py), [SGLang `mem_cache/kv_vmm_backing.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/mem_cache/kv_vmm_backing.py) |  |
| Caches of several kinds: full, window, recurrent | [vLLM `v1/core/kv_cache_coordinator.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/kv_cache_coordinator.py), [vLLM `v1/core/single_type_kv_cache_manager.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/core/single_type_kv_cache_manager.py) | It must still start from any prefix it is asked for |
| One memory pool for all of these | [SGLang `mem_cache/kv`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/mem_cache/kv) |  |
| Checkpoints of recurrent state | [SGLang `mem_cache/mamba_checkpoint_pool.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/mem_cache/mamba_checkpoint_pool.py), [SGLang `mem_cache/prefill_checkpoint.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/mem_cache/prefill_checkpoint.py) | Unsure: choosing where to keep them could be a policy, given handles |
| Replaying inputs in place of recurrent state | [vLLM `v1/worker/replayssm_utils.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/worker/replayssm_utils.py) |  |
| KV in fewer bits | [vLLM `v1/attention/backends/turboquant_attn.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/attention/backends/turboquant_attn.py), [SGLang `mem_cache/kv_cache_dtype.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/mem_cache/kv_cache_dtype.py), [SGLang #56384](https://github.com/sgl-project/sglang/pull/56384) | Changes answers |
| Dropping KV entries by score | [vLLM #56673](https://github.com/vllm-project/vllm/pull/56673), [SGLang #6867](https://github.com/sgl-project/sglang/pull/6867) | Changes answers. Only a title or short extract was read. |
| Moving state layer by layer during a step | [vLLM `distributed/kv_transfer/kv_connector/v1/base.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/distributed/kv_transfer/kv_connector/v1/base.py) |  |
| Streaming state through a small device buffer | [SGLang #58355](https://github.com/sgl-project/sglang/pull/58355) |  |
| Checksums of stored state | [vLLM #72936](https://github.com/vllm-project/vllm/pull/72936), [SGLang `kv_canary`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/kv_canary), [SGLang `disaggregation/checksum.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/disaggregation/checksum.py) |  |
| Placing memory by device and host layout | [vLLM #55841](https://github.com/vllm-project/vllm/pull/55841), [SGLang #54342](https://github.com/sgl-project/sglang/pull/54342) |  |
| Pages spread over devices | [SGLang `mem_cache/page_interleave.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/mem_cache/page_interleave.py) |  |
| A thread that launches and one that collects | [SGLang #47019](https://github.com/sgl-project/sglang/issues/47019), [SGLang `managers/async_d2h_copy_worker.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/async_d2h_copy_worker.py) | The connector already runs each callable in a process of its own |
| Captured graphs by batch shape | [vLLM `compilation`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/compilation), [vLLM `v1/worker/gpu/cudagraph_utils.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/worker/gpu/cudagraph_utils.py) | Choosing a graph by a mode would need a room that says more |
| Faster and fused kernels | [vLLM `v1/attention/backends`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/attention/backends), [SGLang `model_executor`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/model_executor), [SGLang `kernel_plugins`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/kernel_plugins) |  |
| Quantized weights | [vLLM `config/quantization.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/config/quantization.py), [SGLang `layers/quantization`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/layers/quantization) | Another model, to the contract |
| Kernels whose answers don't depend on the batch | [vLLM `docs/features/batch_invariance.md`](https://github.com/vllm-project/vllm/blob/de6c57b/docs/features/batch_invariance.md), [SGLang `batch_invariant_ops`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/batch_invariant_ops) | [What the contract assumes](../../framework/vendor/CALLABLE.md#what-the-answers-depend-on) |
| Two half-batches that overlap | [vLLM `v1/worker/ubatching.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/worker/ubatching.py), [SGLang `batch_overlap/two_batch_overlap.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/batch_overlap/two_batch_overlap.py) |  |
| Lookup guessing on the device | [vLLM #52097](https://github.com/vllm-project/vllm/pull/52097) | Behind `draw` |
| Drafters fed by hidden states: EAGLE, MTP | [vLLM `v1/worker/gpu/spec_decode/eagle`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/worker/gpu/spec_decode/eagle), [SGLang `speculative/eagle_worker_v2.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/speculative/eagle_worker_v2.py) | Behind `draw` |
| Drafters that guess a block: DFlash and its kin | [vLLM `v1/worker/gpu/spec_decode/dflash`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/worker/gpu/spec_decode/dflash), [SGLang `speculative/dflash_worker_v2.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/speculative/dflash_worker_v2.py) | Behind `draw` |
| Checking and guessing in one pass | [vLLM `v1/worker/gpu/spec_decode/single_forward`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/v1/worker/gpu/spec_decode/single_forward), [SGLang `speculative/uno_worker_v2.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/speculative/uno_worker_v2.py) | Behind `draw` |
| How many guesses to check, by confidence and cost | [vLLM `v1/worker/gpu/spec_decode/adaptive_verification.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/worker/gpu/spec_decode/adaptive_verification.py), [vLLM #47131](https://github.com/vllm-project/vllm/pull/47131), [vLLM #73223](https://github.com/vllm-project/vllm/pull/73223), [SGLang #34171](https://github.com/sgl-project/sglang/pull/34171) | Behind `draw` |
| A smaller vocabulary for the drafter | [vLLM `docs/features/speculative_decoding/hierarchical_lm_head.md`](https://github.com/vllm-project/vllm/blob/de6c57b/docs/features/speculative_decoding/hierarchical_lm_head.md), [SGLang `speculative/token_frequency.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/speculative/token_frequency.py) |  |
| Tensor, pipeline, expert and context parallelism | [vLLM `config/parallel.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/config/parallel.py), [SGLang `layers/cp`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/layers/cp), [SGLang `managers/scheduler_pp_mixin.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/scheduler_pp_mixin.py) |  |
| Balancing experts over devices | [vLLM `distributed/eplb`](https://github.com/vllm-project/vllm/tree/de6c57b/vllm/distributed/eplb), [SGLang `eplb`](https://github.com/sgl-project/sglang/tree/c23de43/python/sglang/srt/eplb) |  |
| Experts, layers or tables kept in host memory | [vLLM `config/offload.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/config/offload.py), [SGLang `model_loader/expert_pack_runtime.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/model_loader/expert_pack_runtime.py), [SGLang `layers/engram.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/layers/engram.py), [vLLM #37190](https://github.com/vllm-project/vllm/pull/37190) |  |
| Faster loading of weights | [vLLM `docs/features/preload.md`](https://github.com/vllm-project/vllm/blob/de6c57b/docs/features/preload.md), [vLLM `docs/features/peer_weight_loading.md`](https://github.com/vllm-project/vllm/blob/de6c57b/docs/features/peer_weight_loading.md), [SGLang `weight_cache/daemon.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/weight_cache/daemon.py) |  |
| Saved tuning for the next start | [vLLM `v1/worker/startup_plan.py`](https://github.com/vllm-project/vllm/blob/de6c57b/vllm/v1/worker/startup_plan.py) |  |
| Sparse attention with KV on the host | [vLLM `docs/design/hisparse.md`](https://github.com/vllm-project/vllm/blob/de6c57b/docs/design/hisparse.md), [SGLang `managers/hisparse_coordinator.py`](https://github.com/sgl-project/sglang/blob/c23de43/python/sglang/srt/managers/hisparse_coordinator.py) |  |
