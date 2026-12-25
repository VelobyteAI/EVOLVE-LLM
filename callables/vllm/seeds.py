import torch
from vllm.v1.worker.gpu.sample.gumbel import gumbel_sample

VOCABULARY, SEEDS, ROWS = 151936, 4096, 512
dice = torch.Generator("cuda").manual_seed(1)
logits = torch.full((VOCABULARY,), -30.0, device="cuda")
logits[torch.randperm(VOCABULARY, generator=dice, device="cuda")[:20]] = torch.linspace(2, 0, 20, device="cuda")
chance = float(torch.softmax(logits.double(), 0).square().sum())
slack = 5 * (chance * (1 - chance) / SEEDS) ** 0.5


def draw(seeds, place):
    rows, warm, places = torch.arange(ROWS, dtype=torch.int32, device="cuda"), torch.ones(ROWS, device="cuda"), torch.full((ROWS,), place, dtype=torch.int32, device="cuda")
    return torch.cat([gumbel_sample(logits.repeat(ROWS, 1), rows, warm, part.cuda(), places, apply_temperature=False, is_drafting=False) for part in seeds.split(ROWS)])


for base in (0, 123456789, 2**31 - 2000, 2**32 - 4097):
    seeds = torch.arange(base, base + SEEDS, dtype=torch.int64)
    for place in (10, 1000):
        own = draw(seeds, place)
        assert torch.equal(own, draw(seeds, place)), "the same seed draws another token"
        for name, first, second in (("the next seed", own, draw(seeds + 1, place)), ("a far seed", own, draw(seeds + 777_777_777, place)), ("the next place", own, draw(seeds, place + 1)),
                                    ("the next seed one place earlier", draw(seeds, place + 1), draw(seeds + 1, place)), ("the next seed one place later", own, draw(seeds + 1, place + 1))):
            alike = float((first == second).double().mean())
            assert abs(alike - chance) < slack, f"{name} draws the same token {alike:.3f} of the time, and by chance it would be {chance:.3f}"
print(f"ok   neighbouring seeds draw alike only as often as chance has it, {chance:.3f}, also one place further on")
