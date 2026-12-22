import atexit
from itertools import accumulate

from vllm.engine.arg_utils import EngineArgs
from vllm.sampling_params import SamplingParams
from vllm.v1.core.kv_cache_utils import KVCacheBlockCopy
from vllm.v1.core.sched.output import CachedRequestData, NewRequestData, SchedulerOutput
from vllm.v1.engine.core import EngineCore
from vllm.v1.executor.abstract import Executor
from vllm.v1.kv_cache_interface import is_full_attention_spec


def choose(worker, output, updates, wants, vocabulary, launched):
    import torch

    runner, finite, chosen = worker.model_runner, [], []
    with torch.inference_mode():
        if updates:
            states = runner.req_states
            for name, start, tokens in updates:
                index = states.req_id_to_index[name]
                end = start + len(tokens)
                states.all_token_ids.stage_write(index, start, tokens)
                states.prefill_len.np[index] = end
                states.total_len.stage_write_elem(index, end)
                states.num_computed_tokens.stage_write_elem(index, start)
            states.apply_staged_writes()
        runner.execute_model(output, is_profile=launched)
        state, runner.execute_model_state = runner.execute_model_state, None
        batch = state.input_batch
        reads = [max(1, wants[name]) for name in batch.req_ids]
        places = batch.logits_indices
        if len(places) != sum(reads) or any(
            read > 1 and len(output.scheduled_spec_decode_tokens.get(name, ())) != read - 1
            for name, read in zip(batch.req_ids, reads)
        ):
            ends = batch.query_start_loc_np[1:].tolist()
            places = torch.cat([torch.arange(end - n, end) for end, n in zip(ends, reads)]).to(places.device)
        for part in state.hidden_states[places].split(1024):
            logits = runner.model.compute_logits(part)
            if logits is None:
                continue
            if logits.shape[-1] != vocabulary:
                raise ValueError(f"the model has {logits.shape[-1]} tokens and the worker expects {vocabulary}")
            value, index = logits.max(-1)
            finite += value.isfinite().tolist()
            chosen += index.tolist()
    spans = {name: slice(end - n, end) for name, n, end in zip(batch.req_ids, reads, accumulate(reads))}
    return chosen and {name: chosen[span][: wants[name]] if all(finite[span]) else None for name, span in spans.items()}


def open(config, limits, budget):
    count, length, vocabulary = limits
    engine_args = dict(config.get("engine", {}))
    compilation = dict(engine_args.get("compilation_config") or {})
    size_keys = {
        "cudagraph_capture_sizes",
        "max_cudagraph_capture_size",
        "prefill_cudagraph_capture_token_sizes",
        "max_prefill_cudagraph_capture_tokens",
    }
    if (
        not engine_args.get("enforce_eager")
        and compilation.get("cudagraph_mode") != "NONE"
        and not (size_keys & compilation.keys())
    ):
        compilation["max_prefill_cudagraph_capture_tokens"] = min(budget, max(count * 16, 128))
        engine_args["compilation_config"] = compilation
    drafts = int(config.get("drafts", 0))
    if "speculative_config" not in engine_args and drafts > 0:
        engine_args["speculative_config"] = {
            "method": "ngram",
            "num_speculative_tokens": drafts,
            "prompt_lookup_min": 1,
            "prompt_lookup_max": 1,
        }
    ours = dict(model=config["model"], dtype=config["dtype"], max_model_len=length, max_num_seqs=count)
    ours |= dict(max_num_batched_tokens=budget, enable_prefix_caching=False, async_scheduling=False)
    settings = EngineArgs(**engine_args | ours).create_engine_config()
    parallel = settings.parallel_config
    if not getattr(settings, "use_v2_model_runner", True) or parallel.world_size_across_dp != parallel.tensor_parallel_size:
        raise ValueError("this callable needs model runner V2 and tensor parallelism only")
    engine = EngineCore(settings, Executor.get_class(settings), log_stats=False)
    atexit.register(engine.shutdown)
    cache = engine.scheduler.kv_cache_config
    specs = [group.kv_cache_spec for group in cache.kv_cache_groups]
    if len(specs) != 1 or not is_full_attention_spec(specs[0]):
        raise ValueError("this callable needs a model with one kind of full attention")
    size = specs[0].block_size
    each = -(-length // size)
    if cache.num_blocks <= count * each:
        raise ValueError(f"the cache has {cache.num_blocks} blocks and {count * each + 1} are needed")
    sampling = SamplingParams(temperature=0.0, max_tokens=1)
    spec_limit = settings.num_speculative_tokens
    resident = {}

    def blocks(sequence, tokens):
        first = 1 + sequence * each
        return list(range(first, first - (-tokens // size)))

    def request(sequence, history, tokens):
        whole = history + tokens
        fixed = dict(mm_features=[], sampling_params=sampling, pooling_params=None, lora_request=None)
        fixed |= dict(prompt_token_ids=whole, prefill_token_ids=whole, num_computed_tokens=len(history))
        return NewRequestData(req_id=str(sequence), block_ids=(blocks(sequence, len(whole)),), **fixed)

    def forward(mode, moves, rows):
        copied = {target for _, target, _ in moves}
        finished = {str(seq) for seq in copied if seq in resident}
        new_reqs, updates = [], []
        cached_ids, cached_blocks, cached_computed, cached_outputs = [], [], [], []
        spec, next_resident = {}, {}
        for sequence, history, tokens, want in rows:
            name = str(sequence)
            start, end = len(history), len(history) + len(tokens)
            need_blocks = -(-end // size)
            held = resident.get(sequence)
            if (
                held is not None
                and sequence not in copied
                and start > 0
                and start <= len(held[0])
                and held[0][:start] == history
            ):
                prev_tokens, prev_blocks = held
                extra = (blocks(sequence, end)[prev_blocks:],) if need_blocks > prev_blocks else None
                cached_ids.append(name)
                cached_blocks.append(extra)
                cached_computed.append(start)
                cached_outputs.append(0)
                updates.append((name, start, tokens))
                next_resident[sequence] = (history + tokens, max(prev_blocks, need_blocks))
            else:
                if sequence in resident:
                    finished.add(name)
                new_reqs.append(request(sequence, history, tokens))
                next_resident[sequence] = (history + tokens, need_blocks)
            if spec_limit and 1 < want <= len(tokens) and want - 1 <= spec_limit:
                spec[name] = tokens[-(want - 1) :]
        output = SchedulerOutput.make_empty()
        output.finished_req_ids = finished
        output.scheduled_new_reqs = new_reqs
        output.scheduled_cached_reqs = CachedRequestData(
            req_ids=cached_ids,
            new_token_ids=[],
            new_block_ids=cached_blocks,
            num_computed_tokens=cached_computed,
            num_output_tokens=cached_outputs,
        )
        output.scheduled_spec_decode_tokens = spec
        output.num_scheduled_tokens = {str(sequence): len(tokens) for sequence, _, tokens, _ in rows}
        output.total_num_scheduled_tokens = sum(output.num_scheduled_tokens.values())
        output.num_common_prefix_blocks = [0]
        pairs = [zip(blocks(source, keep), blocks(target, keep)) for source, target, keep in moves]
        output.kv_cache_block_copies = [KVCacheBlockCopy(*pair) for run in pairs for pair in run]
        wants = {str(row[0]): row[3] for row in rows}
        replies = engine.model_executor.collective_rpc(
            choose, args=(output, updates, wants, vocabulary, bool(mode))
        )
        for seq in copied:
            resident.pop(seq, None)
        resident.update(next_resident)
        answers = next(filter(None, replies))
        return [answers[str(row[0])] for row in rows]

    if forward(0, [], [(0, [], [0], 1)]) == [None]:
        raise ValueError("the model has no finite answer")
    return forward, 2 if settings.compilation_config.cudagraph_mode else 1
