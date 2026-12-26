from operator import eq

from vllm.v1.core.kv_cache_utils import KVCacheBlockCopy
from vllm.v1.core.sched.output import CachedRequestData, SchedulerOutput


def continues(told, own, shared):
    return all(map(eq, told, own)) and (not shared or len(told) <= len(own))


def complete(tokens):
    if tokens == [-1]:
        raise RuntimeError("the text before a token still to come is not there any more")


def ordered(cached, sizes, finished=(), new=(), pairs=(), spec=()):
    output = SchedulerOutput.make_empty()
    if cached:
        ids, blocks, computed, outs = map(list, zip(*cached))
        output.scheduled_cached_reqs = CachedRequestData(ids, [], blocks, computed, outs)
    output.finished_req_ids, output.scheduled_new_reqs, output.scheduled_spec_decode_tokens = set(finished), list(new), dict(spec)
    output.num_scheduled_tokens, output.total_num_scheduled_tokens, output.num_common_prefix_blocks = sizes, sum(sizes.values()), [0]
    output.kv_cache_block_copies = [KVCacheBlockCopy(*pair) for pair in pairs]
    return output


def grown(name, told, own, start):
    return name, (own[len(told) :],) if len(own) > len(told) else None, start, 0


class Known:
    def __init__(self, most, shared, room, request, alike):
        self.most, self.shared, self.room, self.request, self.alike = most, shared, room, request, alike
        self.held, self.names, self.told = {}, set(), {}

    def settings(self, sequence):
        return self.held[sequence][1]

    def forget(self):
        self.held.clear()

    def order(self, rows, copied, pairs, spec):
        finished, new, cached, updates, changes, told_now = {str(s) for s in copied if self.held.pop(s, None)}, [], [], [], {}, {}
        for sequence, history, tokens, _, settings in rows:
            name, start = str(sequence), len(history)
            own, (told, under) = self.room(sequence, start + len(tokens)), self.held.pop(sequence, ([], []))
            if told and start and continues(told, own, self.shared) and self.alike(under, settings):
                cached.append(grown(name, told, own, start))
                updates.append((name, start, tokens))
                if under != settings:
                    changes[name] = settings
                own = max(told, own, key=len)
            else:
                complete(tokens)
                told and finished.add(name)
                new.append(self.request(sequence, history, tokens, settings))
            told_now[sequence] = own, settings
        while len(self.held) + len(rows) > self.most:
            del self.held[next(iter(self.held))]
        self.told = {**self.held, **told_now}
        names = set(map(str, self.told))
        finished |= self.names - names
        self.names |= names
        self.forget()
        return ordered(cached, {str(sequence): len(tokens) for sequence, _, tokens, *_ in rows}, finished, new, pairs, spec), updates, changes

    def launched(self):
        self.held.update(self.told)
        self.names.intersection_update(map(str, self.told))

    def lengthen(self, ends, more):
        cached = []
        for sequence, end in ends.items():
            told, under = self.held[sequence]
            own = max(told, self.room(sequence, end + more), key=len)
            cached.append(grown(str(sequence), told, own, end))
            self.held[sequence] = own, under
        return ordered(cached, {str(sequence): more for sequence in ends}), [(str(sequence), end, [0] * more) for sequence, end in ends.items()]
