import torch


class Host:
    def __init__(self, engine, groups, size):
        if engine.vllm_config.parallel_config.world_size > 1:
            raise ValueError("host_bytes needs a model on one card")
        runner = engine.model_executor.driver_worker.worker.model_runner
        blocks, pages, self.parts = runner.kv_cache_config.num_blocks, {}, {}
        for group in groups:
            layers = [runner.kv_caches_by_layer[name] for name in runner.kv_cache_config.kv_cache_groups[group].layer_names]
            tensors = [tensor for layer in layers for tensor in (layer if isinstance(layer, (list, tuple)) else [layer])]
            for tensor in tensors:
                whole = tensor.untyped_storage()
                if whole.nbytes() != tensor.shape[0] * tensor.stride(0) * tensor.element_size() or tensor.shape[0] % blocks:
                    raise ValueError("host_bytes needs a cache whose tensors have one page for each block")
                pages.setdefault(whole.data_ptr(), torch.empty(0, dtype=torch.uint8, device=tensor.device).set_(whole).view(blocks, -1))
            self.parts[group] = sorted({list(pages).index(tensor.untyped_storage().data_ptr()) for tensor in tensors})
        self.card = list(pages.values())
        self.places = size // sum(page.shape[1] for page in self.card)
        self.host = [torch.empty((self.places, page.shape[1]), dtype=torch.uint8, pin_memory=True) for page in self.card]
        self.free, self.out, self.back, self.under_way = list(range(self.places)), torch.cuda.Stream(), torch.cuda.Stream(), []

    def copy(self, moves, back):
        way = self.back if back else self.out
        way.wait_stream(torch.cuda.current_stream())
        with torch.cuda.stream(way):
            for group, block, place in moves:
                for part in self.parts[group]:
                    card, host = self.card[part][block], self.host[part][place]
                    card.copy_(host, non_blocking=True) if back else host.copy_(card, non_blocking=True)
        event = way.record_event()
        self.under_way = [other for other in self.under_way if not other.query()] + [event]
        return event

    def wait(self):
        self.under_way = [event for event in self.under_way if not event.query()]
        if self.under_way:
            self.under_way.pop(0).synchronize()
            return True
        return False
