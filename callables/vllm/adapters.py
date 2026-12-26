import json
import sys
from contextlib import contextmanager
from os.path import isfile

RANKS = (1, 8, 16, 32, 64, 128, 256, 320, 512)
OUTSIDE = {"lm_head", "embed_tokens"}


@contextmanager
def blaming(name):
    try:
        yield
    except Exception as error:
        raise ValueError(f"the adapter {name} cannot be used: {error}") from error


def layers(path):
    from safetensors import safe_open

    if not isfile(f"{path}/adapter_config.json") or not isfile(f"{path}/adapter_model.safetensors"):
        raise ValueError("its folder needs adapter_config.json and adapter_model.safetensors")
    with safe_open(f"{path}/adapter_model.safetensors", "pt") as file:
        shapes = {name: file.get_slice(name).get_shape() for name in file.keys()}
    parts = {name.partition(".lora_")[0].rpartition(".")[2] for name in shapes if ".lora_" in name}
    other = sorted({name.rpartition(".")[0] for name in shapes if ".lora_" not in name} | parts & OUTSIDE | {"lora_embedding" for name in shapes if ".lora_embedding" in name})
    if other or not parts:
        raise ValueError(f"it changes {', '.join(other) or 'nothing'}, and only adapters for the layers between the embeddings and the output work here")
    with open(f"{path}/adapter_config.json") as file:
        made = json.load(file).get("base_model_name_or_path")
    return parts, max(shape[0] for name, shape in shapes.items() if ".lora_A" in name), made


def missing(worker):
    manager = worker.model_runner.lora_manager._adapter_manager
    return sorted({name for adapter in manager._registered_adapters.values() for name in adapter.loras} - set(manager.modules))


class Adapters:
    def __init__(self, config):
        named, base = config["adapters"], config.get("base")
        if not isinstance(base, str) or base in named:
            raise ValueError("adapters needs base, the name by which clients ask for the model without one")
        odd = [name for name in (base, *named) if not (name and name.isascii() and name.isprintable()) or json.dumps(name) != f'"{name}"']
        if odd:
            raise ValueError(f"the name {ascii(odd[0])} cannot be used: only letters, digits and signs of ASCII without quotes and backslashes, since a client may write others in two ways")
        if config.get("early_room") or config.get("engine", {}).get("speculative_config"):
            raise ValueError("adapters do not work with early_room or a speculative_config yet")
        self.paths, parts, rank = named, set(), 1
        for name, path in named.items():
            with blaming(name):
                own, size, made = layers(path)
            print(f"the adapter {name} was made for {made or 'a model it does not name'}, and the model is {config['model']}", file=sys.stderr, flush=True)
            parts, rank = parts | own, max(rank, size)
        if rank > RANKS[-1]:
            raise ValueError(f"an adapter has the rank {rank}, and vLLM takes {RANKS[-1]} at most")
        self.wanted = dict(enable_lora=True, max_loras=len(named), max_cpu_loras=len(named), max_lora_rank=next(size for size in RANKS if size >= rank), lora_target_modules=sorted(parts))
        self.menu, self.requests = {"model": {"form": [base, *named], "state": "compared"}}, {}

    @staticmethod
    def suits(dtype):
        if str(dtype) not in ("torch.bfloat16", "torch.float16"):
            raise ValueError(f"vLLM's kernels for adapters take only bfloat16 and float16, and the model is in {dtype}")

    def load(self, executor):
        from vllm.lora.request import LoRARequest

        for number, (name, path) in enumerate(self.paths.items(), 1):
            request = LoRARequest(name, number, path)
            with blaming(name):
                if not executor.add_lora(request):
                    raise ValueError("vLLM does not take it")
                lacking = executor.collective_rpc(missing)[0]
                if lacking:
                    raise ValueError(f"vLLM does not apply it to {', '.join(lacking[:3])}")
            self.requests[json.dumps(name).encode()] = request

    def of(self, settings):
        return next((self.requests.get(value) for name, value in settings if name == "model"), None)
