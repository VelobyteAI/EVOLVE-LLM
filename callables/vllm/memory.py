from vllm.v1.core.kv_cache_utils import get_block_hash, make_block_hash_with_group_id
from vllm.v1.core.single_type_kv_cache_manager import CircularBufferManager, MambaManager

from host import Host

ENDS = 100_000


class State:
    def __init__(self, group, key, block):
        self.group, self.key, self.block, self.tokens, self.users, self.place, self.copy, self.entered = group, key, block, block.block_hash_num_tokens, 1, None, None, True

    def still(self):
        return self.copy is None or self.copy.query()


class Memory:
    def __init__(self, engine, host_bytes=0):
        self.scheduler, self.cache = engine.scheduler, engine.scheduler.kv_cache_manager
        self.pool, self.managers = self.cache.block_pool, self.cache.coordinator.single_type_managers
        self.states = [(group, manager) for group, manager in enumerate(self.managers) if isinstance(manager, MambaManager) and manager.prefix_caching]
        for _, manager in self.states:
            manager.keep_decode_resume_state = False
        self.host = Host(engine, [group for group, _ in self.states], host_bytes) if host_bytes and self.states else None
        self.left, self.outdone, self.ends, self.counted = [], {}, {}, dict(copied_out=0, copied_back=0, found_on_card=0, no_room_to_rest=0)

    def free(self):
        return self.pool.get_num_free_blocks()

    def needs(self, request, found=0):
        tokens = request.num_tokens_with_spec + request.num_output_placeholders
        blocks = 0
        for manager in self.managers:
            if isinstance(manager, CircularBufferManager):
                continue
            state = isinstance(manager, MambaManager)
            table = len(manager.req_to_blocks.get(request.request_id, ()))
            more = max(0, -(-(tokens + (0 if state else self.scheduler.num_lookahead_tokens)) // manager.block_size) - table)
            blocks += min(more, 1) + (request.num_computed_tokens < request.num_prompt_tokens) if state else max(0, more - found // manager.block_size)
        return blocks

    def short(self):
        if not self.scheduler.waiting:
            return False
        tokens = self.scheduler.waiting.peek_request().num_tokens + self.scheduler.num_lookahead_tokens
        return self.free() < sum(2 + manager.num_speculative_blocks if isinstance(manager, MambaManager) else 1 if isinstance(manager, CircularBufferManager) else 1 - (-tokens // manager.block_size)
                                 for manager in self.managers)

    def fitting(self, streams):
        free, spare, first, runs = self.free(), len(self.managers), True, []
        for stream in streams:
            needs = self.needs(stream.request)
            if not needs or needs + (0 if first else spare) <= free:
                runs.append(stream)
                free -= needs
            first = first and not needs
        return runs

    def held(self, streams):
        return {group: len({id(stream.held[group]) for stream in streams if group in stream.held and stream.held[group].block}) for group, _ in self.states}

    def inherit(self, stream, others):
        known = set(stream.request.block_hashes)
        for group, _ in self.states:
            held = [other.held[group] for other in others if group in other.held and get_block_hash(other.held[group].key) in known]
            if held:
                stream.held[group] = max(held, key=lambda state: state.tokens)
                stream.held[group].users += 1

    def keep(self, streams):
        for name, stream in streams.items():
            for group, manager in self.states:
                hit = manager._req_hit.get(name)
                size, newest = manager._req_tip.get(name) or (0, hit)
                state = stream.held.get(group)
                if newest is None or state and size <= state.tokens:
                    continue
                self.ends[newest] = size
                found = self.pool.get_cached_block(newest, [group])
                if found and (size % manager.block_size == 0 or not any(found[0] is own for own in manager.req_to_blocks.get(name, ()))):
                    self.pool.touch(found)
                    stream.held[group] = State(group, make_block_hash_with_group_id(newest, group), found[0])
                    self.outdo(stream.request, state.block if state else next(iter(hit and self.pool.get_cached_block(hit, [group]) or ()), None), found[0])
                    self.release([state] if state else [])
        for old in list(self.ends)[: len(self.ends) - ENDS]:
            del self.ends[old]
        self.hand_over(streams.values())

    def reached(self, request):
        return next((self.ends[known] for known in reversed(request.block_hashes) if known in self.ends), 0)

    def outdo(self, request, old, new):
        unit = self.pool.hash_block_size
        if old and old is not new and old.block_hash_num_tokens != request.shared_prefix_boundary // unit * unit:
            self.outdone[old.block_id] = old, old.block_hash

    def hand_over(self, streams):
        held = {state.block.block_id for stream in streams for state in stream.held.values() if state.block}
        left = {name: (block, known) for name, (block, known) in self.outdone.items() if block.block_hash == known and name not in held}
        self.pool.deprioritize_blocks([block for block, _ in left.values() if not block.ref_cnt])
        self.outdone = {name: one for name, one in left.items() if one[0].ref_cnt}

    def release(self, states):
        for state in states:
            state.users -= 1
            if not state.users:
                self.left.append(state)
        self.clear()

    def clear(self):
        gone = [state for state in self.left if state.still()]
        self.left = [state for state in self.left if state not in gone]
        self.pool.free_blocks([state.block for state in gone if state.block])
        if self.host:
            self.host.free += [state.place for state in gone if state.place is not None]

    def vacate(self, states):
        self.outdone.update({state.block.block_id: (state.block, state.block.block_hash) for state in states})
        self.pool.free_blocks([state.block for state in states])
        for state in states:
            state.block = None

    def set_aside(self, streams, resting=()):
        self.clear()
        if not self.host:
            return
        waiting, streams = [stream for stream in streams if not stream.told], [*streams, *resting]
        needed = {id(state) for stream in waiting for state in stream.held.values()}
        idle = {id(state): state for stream in streams for state in stream.held.values() if state.block and id(state) not in needed and state.still()}
        self.vacate([state for state in idle.values() if state.place is not None])
        away = [state for state in idle.values() if state.block][: len(self.host.free)]
        for state in away:
            state.place = self.host.free.pop()
        self.copy(away, False)
        for stream in resting:
            if any(state.block and state.place is None and id(state) not in needed for state in stream.held.values()):
                self.counted["no_room_to_rest"] += 1
                self.forget(stream)
        self.hand_over(streams)

    def forget(self, stream):
        states, stream.held = [*stream.held.values()], {}
        self.release(states)

    def copy(self, states, back):
        if states:
            event = self.host.copy([(state.group, state.block.block_id, state.place) for state in states], back)
            self.counted["copied_back" if back else "copied_out"] += len(states)
            for state in states:
                state.copy = event

    def absent(self, stream):
        for state in stream.held.values():
            if not state.block and (found := self.pool.get_cached_block(get_block_hash(state.key), [state.group])):
                self.pool.touch(found)
                state.block, state.entered = found[0], True
                self.counted["found_on_card"] += 1
        return [state for state in stream.held.values() if not state.block]

    def bring(self, stream):
        if absent := self.absent(stream):
            if len(absent) > self.free():
                return False
            for state, block in zip(absent, self.pool.get_new_blocks(len(absent))):
                state.block, state.entered = block, False
            self.copy(absent, True)
        coming = [state for state in stream.held.values() if not state.entered]
        if not all(state.still() for state in coming):
            return False
        for state in coming:
            self.pool._insert_block_hash(state.key, state.block, state.tokens)
            state.entered = True
        return True

    def wait(self):
        return self.host is not None and self.host.wait()

    def stay(self, request, tokens, held=None):
        managers = [manager for manager in self.managers if not isinstance(manager, (CircularBufferManager, MambaManager))]
        if held is None:
            blocks = [block for manager in managers for block in manager.req_to_blocks.get(request.request_id, ())[: -(-tokens // manager.block_size)]]
        else:
            blocks = held if len(managers) > 1 else held[: -(-tokens // managers[0].block_size)]
        self.pool.touch(blocks)
        return blocks

    def leave(self, blocks):
        self.pool.free_blocks(blocks)


def shared(settings, cache, most, beyond, places=0, running=None):
    model, longest = settings.model_config, settings.model_config.max_model_len
    step = max(group.block_size for group in cache.kv_cache_groups)

    def blocks(steps):
        model.max_model_len = steps * step
        return sum(group.max_allocated_blocks_per_request(settings) for group in cache.kv_cache_groups)

    try:
        needed = [blocks(steps) for steps in range(1, max(2, -(-longest // step)) + 1)]
    finally:
        model.max_model_len = longest
    each, edges = max(1, needed[-1] - needed[-2]), -(-(most + 1) * beyond // step)
    fixed = max(taken - each * steps for steps, taken in enumerate(needed, 1))
    own = fixed - sum(group.manager_config.params.num_prefill_checkpoint_blocks for group in cache.kv_cache_groups if issubclass(group.manager_cls, MambaManager))
    states = sum(issubclass(group.manager_cls, MambaManager) for group in cache.kv_cache_groups)
    running = min(most, running or most)
    beside = own * running + states * (most - running) - min(places, states * most)
    whole = (cache.num_blocks - 1 - beside - edges - fixed) // each * step
    if whole < longest - 1:
        raise ValueError(f"the cache has {cache.num_blocks} blocks: {most} texts, {running} of them running, take {beside} together before their tokens, {edges} together where they end and one more {fixed}, and what is left holds {max(0, whole)} tokens, but one text may have {longest - 1}")
    print(f"texts share {whole} tokens in steps of {step}, and together, with {running} running, they take {beside} of {cache.num_blocks} blocks beside their tokens; with all {most} places taken a text may have {whole // most} on average", flush=True)
    return whole, step
