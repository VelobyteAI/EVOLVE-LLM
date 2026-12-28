import random
import sys
from os.path import abspath, dirname
from types import SimpleNamespace as Made

import torch
from vllm.v1.core.kv_cache_manager import KVCacheManager
from vllm.v1.core.kv_cache_utils import make_block_hash_with_group_id
from vllm.v1.core.single_type_kv_cache_manager import FullAttentionManager, MambaManager
from vllm.v1.kv_cache_interface import AttentionSpec, KVCacheConfig, KVCacheGroup, MambaSpec

sys.path.insert(0, dirname(abspath(__file__)))
import memory
from shelf import Shelf

BLOCKS, BLOCK, UNIT, PLACES = 40, 256, 32, 24


class Copy:
    done = False

    def query(self):
        return self.done


class Host:
    def __init__(self, engine, groups, size):
        self.places, self.free, self.calls = size, list(range(size)), []
        self.card, self.kept = {}, {}

    def copy(self, moves, back):
        self.calls.append((moves, back, Copy()))
        return self.calls[-1][2]

    def finish(self, some=None):
        ended = self.calls if some is None else some.sample(self.calls, some.randint(0, len(self.calls)))
        self.calls = [call for call in self.calls if call not in ended]
        for moves, back, event in ended:
            for _, block, place in moves:
                if back:
                    self.card[block] = self.kept[place]
                else:
                    self.kept[place] = self.card[block]
            event.done = True


memory.Host = Host
state = MambaManager.layer_config(MambaSpec(block_size=BLOCK, shapes=((4,),), dtypes=(torch.float32,)), enable_prefix_caching=True, num_prefill_checkpoint_blocks=1, prefill_checkpoint_alignment=UNIT)
layers = [FullAttentionManager.layer_config(AttentionSpec(block_size=BLOCK, num_kv_heads=1, head_size=8, dtype=torch.float16, dcp_sharded=False)), state, state, state]
cache = KVCacheManager(KVCacheConfig(num_blocks=BLOCKS, kv_cache_tensors=[], kv_cache_groups=[KVCacheGroup.from_layers({f"layer{n}": layer}) for n, layer in enumerate(layers)]), 8192, BLOCK, UNIT, enable_caching=True)
kept = memory.Memory(Made(scheduler=Made(kv_cache_manager=cache, num_lookahead_tokens=0)), PLACES)
host, pool, dice = kept.host, kept.pool, random.Random(3)
GROUPS, ALL = [group for group, _ in kept.states], kept.free()
assert len(GROUPS) == 3


class Text(Made):
    __hash__, __eq__ = object.__hash__, object.__eq__


def ask(names, before=None):
    hashes = [*(before.request.block_hashes if before else []), dice.randbytes(32)]
    text = Text(told=[], held={}, request=Made(block_hashes=hashes, shared_prefix_boundary=0, request_id=hashes[-1]))
    kept.inherit(text, names)
    return text


def answer(text):
    for (group, manager), block in zip(kept.states, pool.get_new_blocks(3)):
        name, newest = str(id(text)), text.request.block_hashes[-1]
        pool._insert_block_hash(make_block_hash_with_group_id(newest, group), block, UNIT * len(text.request.block_hashes))
        manager._req_tip[name], host.card[block.block_id] = (UNIT * len(text.request.block_hashes), newest), (newest, group)
        kept.keep({name: text})
        pool.free_blocks([block])
        del manager._req_tip[name]
    text.told.append(1)


def right(text, newest):
    return all(state.block and state.block.ref_cnt and host.card[state.block.block_id] == (newest, group) for group, state in text.held.items())


first = ask([])
answer(first)
assert kept.free() == ALL - 3
kept.set_aside([first])
assert kept.free() == ALL - 3, "blocks are free before they are copied"
host.finish()
kept.set_aside([first])
assert kept.free() == ALL and len(host.free) == PLACES - 3, "the blocks of a copied state are not free"
newest = first.request.block_hashes[-1]
pool.free_blocks(pool.get_new_blocks(ALL))
second, third = ask([first], first), ask([first], first)
assert kept.reached(second.request) == UNIT and not kept.reached(ask([]).request), "it is forgotten how far a text was read, or made up"
assert not kept.bring(second) and not kept.bring(third) and kept.free() == ALL - 3, "one state comes back twice"
kept.release(first.held.values())
kept.set_aside([second, third])
assert not any(pool.get_cached_block(newest, [group]) for group in GROUPS), "a state is found before it is there"
host.finish()
assert kept.bring(second) and kept.bring(third) and right(second, newest) and right(third, newest)
assert all(pool.get_cached_block(newest, [group]) for group in GROUPS)
answer(second)
kept.set_aside([second, third])
assert right(third, newest), "a state goes while a text still waits for it"
for text in (second, third):
    kept.release(text.held.values())
host.finish()
kept.clear()
assert kept.free() == ALL and len(host.free) == PLACES and not kept.left
print("ok   a state goes when it is copied, and is found when it is back")

texts, turns, shelf, rested, recalled = [], 0, Shelf(kept), 0, 0
for _ in range(20000):
    kind = dice.random()
    if kind < 0.2 and len(texts) < 9:
        resting = shelf.resting({text.request.request_id for text in texts})
        before = dice.choice([text for text in texts + resting if text.told] or [None])
        texts.append(ask(texts + resting, before))
        recalled += before in resting and bool(texts[-1].held)
    elif kind < 0.5 and (waiting := [text for text in texts if not text.told]) and kept.free() >= 6:
        text = dice.choice(waiting)
        if kept.bring(text):
            assert not text.held or any(right(text, one) for one in text.request.block_hashes[:-1]), "another state came back"
            turns += bool(text.held)
            answer(text)
    elif kind < 0.65 and texts:
        text, live = texts.pop(dice.randrange(len(texts))), {text.request.request_id for text in texts}
        if dice.random() < 0.7:
            shelf.save(dice.randrange(5), text, live)
            rested += 1
        shelf.leave(text)
    elif kind < 0.8:
        host.finish(dice)
    elif kind < 0.85:
        pool.free_blocks(pool.get_new_blocks(kept.free()))
    resting = shelf.resting({text.request.request_id for text in texts})
    kept.set_aside(texts, resting)
    held = {id(state): state for text in texts + resting for state in text.held.values()} | {id(state): state for state in kept.left}
    assert len(host.free) + sum(state.place is not None for state in held.values()) == PLACES, "a place is lost"
    assert kept.free() == ALL - sum(state.block is not None for state in held.values()), "a block is lost"
for place in list(shelf.texts):
    shelf.save(place, None, {text.request.request_id for text in texts})
for text in texts:
    shelf.leave(text)
host.finish()
kept.clear()
assert kept.free() == ALL and len(host.free) == PLACES, "something is held that nobody uses"
assert turns > 500 and recalled > 200 and kept.counted["copied_back"] > 500 and kept.counted["no_room_to_rest"]
print(f"ok   {turns} texts went on from their own state, {recalled} of them from one of {rested} that rested, {kept.counted}")
