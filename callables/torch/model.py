import os

import torch
from transformers import AutoModelForCausalLM, Cache


class Slots(Cache):
    def __init__(self, count, length):
        super().__init__(layers=[])
        self.shape = count, length
        self.store, self.shelf = {}, {}

    def place(self, rows, starts, sizes):
        self.rows = torch.tensor(rows)
        self.extent = max(start + size for start, size in zip(starts, sizes))
        self.real = torch.arange(max(sizes)) < torch.tensor(sizes)[:, None]
        row, offset = self.real.nonzero(as_tuple=True)
        self.target = self.rows[row], torch.tensor(starts)[row] + offset

    def update(self, keys, values, layer, *args, **kwargs):
        news, (count, length) = (keys, values), self.shape
        if layer not in self.store:
            self.store[layer] = [n.new_zeros(count, n.shape[1], length, n.shape[3]) for n in news]
        real, rows, row, slot = (index.to(keys.device) for index in (self.real, self.rows, *self.target))
        for held, new in zip(self.store[layer], news):
            held[row, :, slot] = new.transpose(1, 2)[real]
        return tuple(held[rows, :, : self.extent] for held in self.store[layer])

    def clear(self, rows):
        for held in (held for pair in self.store.values() for held in pair):
            held[rows] = 0

    def copy(self, moves):
        sources, targets, keeps = zip(*moves)
        for held in (held for pair in self.store.values() for held in pair):
            held[list(targets), :, : max(keeps)] = held[list(sources), :, : max(keeps)]

    def carry(self, source, target, length):
        rows = [held for pair in self.store.values() for held in pair]
        if source[0]:
            text = self.shelf[source]
        else:
            text = [held[source[1]] for held in rows]
        if target[0]:
            self.shelf[target] = [part[:, :length].to("cpu", copy=True) for part in text]
        else:
            for held, part in zip(rows, text, strict=True):
                held[target[1], :, :length] = part[:, :length].to(held.device)


def choose(logits, wants, vocabulary):
    if logits.shape != (sum(wants), vocabulary):
        raise ValueError(f"the model gave logits of shape {logits.shape} for {sum(wants)} answers of {vocabulary} tokens")
    value, index = logits.max(-1)
    parts = zip(value.isfinite().cpu().split(wants), index.cpu().split(wants))
    return [chosen.tolist() if finite.all() else None for finite, chosen in parts]


def groups(rows, budget):
    group = []
    for place, row in sorted(enumerate(rows), key=lambda item: len(item[1][2])):
        if group and (len(group) + 1) * len(row[2]) > budget:
            yield group
            group = []
        group.append((place, row))
    yield group


def cached(model, limits, budget):
    slots, dirty = Slots(*limits[:2]), set()

    def run(rows):
        names, histories, tokens, wants, _ = zip(*rows)
        starts, sizes = [len(h) for h in histories], [len(t) for t in tokens]
        slots.place(names, starts, sizes)
        width, device = max(sizes), model.device
        padded = torch.tensor([t + [0] * (width - len(t)) for t in tokens], device=device)
        positions = (torch.tensor(starts)[:, None] + torch.arange(width)).to(device)
        hidden = torch.arange(slots.extent, device=device) > positions[:, :, None]
        mask = torch.zeros(hidden.shape, dtype=model.dtype, device=device).masked_fill(hidden, float("-inf"))
        first = torch.tensor([[size - want] for size, want in zip(sizes, wants)])
        wanted = (slots.real & (torch.arange(width) >= first)).to(device)
        settings = dict(past_key_values=slots, use_cache=True, logits_to_keep=wanted)
        out = model(padded, attention_mask=mask[:, None], position_ids=positions, **settings)
        answers = choose(out.logits, wants, limits[2])
        dirty.difference_update(name for name, answer in zip(names, answers) if answer is not None)
        return answers

    @torch.inference_mode()
    def forward(mode, moves, rows):
        names = {row[0] for row in rows}
        slots.clear(list(dirty & names))
        dirty.update(names)
        if moves:
            slots.copy(moves)
        results = [None] * len(rows)
        for group in groups(rows, 0 if mode else budget):
            for (place, _), chosen in zip(group, run([row for _, row in group])):
                results[place] = chosen
        return results

    @torch.inference_mode()
    def carry(source, target, length):
        if not target[0]:
            slots.clear([target[1]])
            dirty.discard(target[1])
        slots.carry(source, target, length)

    return forward, 2, carry


def recomputed(model, limits):
    @torch.inference_mode()
    def forward(mode, moves, rows):
        def run(history, tokens, want):
            whole = torch.tensor([history + tokens], device=model.device)
            return choose(model(whole, use_cache=False, logits_to_keep=want).logits[0], [want], limits[2])[0]

        return [run(*row) if row[-1] else [] for _, *row, _ in rows]

    return forward, 1, None


def open(config, limits, budget):
    torch.set_num_threads(config.get("threads", torch.get_num_threads()))
    settings = dict(revision=config.get("revision", "main"), dtype=config["dtype"], device_map=config["device"])
    model = AutoModelForCausalLM.from_pretrained(config["model"], attn_implementation="sdpa", **settings).eval()
    shape = model.config.get_text_config()
    if limits[1] > shape.max_position_embeddings:
        raise ValueError(f"the model has {shape.max_position_embeddings} positions")
    whole = set(getattr(shape, "layer_types", None) or ["full_attention"]) == {"full_attention"}
    if not config.get("cache", True):
        forward, modes, carry = recomputed(model, limits)
    elif whole and not getattr(shape, "sliding_window", None):
        forward, modes, carry = cached(model, limits, budget)
    else:
        raise ValueError("this model does not use full attention throughout: set cache to false")
    if forward(0, [], [(0, [], [0], 1, [])]) == [None]:
        raise ValueError("the model has no finite answer")
    places = config.get("places", 0) if carry else 0
    return (forward, modes, [(os.getpid(), places, 0)], carry) if places else (forward, modes)
