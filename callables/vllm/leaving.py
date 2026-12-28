import json
import sys
from os.path import abspath, dirname

here = dirname(abspath(__file__))
sys.path[:0] = [here, f"{here}/../process"]
import serve
import torch

LENGTH, VOCABULARY = 512, 151936
config = {**json.load(open(sys.argv[1])), "places": 2, "store_bytes": 1_000_000_000, "store": 1}
model = serve.Model(f"{here}/model.py", 1)
model.open([4, LENGTH, VOCABULARY], 2048, config)
_, carry = model.stores[:2]
transfer, launch = model.module.transfer, model.module.launch
load = [torch.rand(4096, 4096, device="cuda") for _ in range(2)]


def slow(worker, *rest):
    with torch.cuda.stream(worker.shelf[1]):
        for _ in range(60):
            load[0] @ load[1]
    transfer(worker, *rest)


def unheld(worker, output, updates, changes, wants, vocabulary, plain, turn, held, *rest):
    launch(worker, output, updates, changes, wants, vocabulary, plain, turn, False, *rest)


def once(worker, *rest):
    model.module.launch = unheld if sys.argv[2:] == ["forgotten"] else launch
    raise MemoryError("planted: a launch fails before it waits for the copy")


def ask(sequence, history, tokens):
    return serve.settled(model.forward(0, [], [(sequence, history, tokens, 1, [])]))[0]


def text(salt):
    return [(n * 7919 + salt * 104729) % 100000 + 100 for n in range(400)]


wrong = 0
for salt in range(6):
    kept, other = text(salt), text(salt + 50)
    ask(0, [], kept)
    usual = ask(0, kept[:-1], kept[-1:])
    model.module.transfer = slow
    carry((0, 0), (1, 0), len(kept) - 1)
    model.module.transfer, model.module.launch = transfer, once
    try:
        ask(0, [], other)
        raise SystemExit("the planted fault did not happen")
    except MemoryError:
        ask(0, [], other)
    carry((1, 0), (0, 1), len(kept) - 1)
    wrong += ask(1, kept[:-1], kept[-1:]) != usual
print("ok   a text on its way to the store is kept, also after a failed launch" if not wrong else f"FAIL {wrong} of 6 texts came back changed from the store")
sys.exit(bool(wrong))
