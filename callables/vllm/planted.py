import os
from functools import wraps

HERE = os.path.dirname(os.path.abspath(__file__))
FAULTS = os.environ["PLANTED"].split("+")
with open(f"{HERE}/model.py") as file:
    source = file.read()
exec(compile(source, f"{HERE}/model.py", "exec"))
PLANTS = {}


def plants(function):
    def plant(fault):
        PLANTS[fault.__name__.replace("_", "-")] = function, fault
        return fault

    return plant


def busy():
    import torch

    return [torch.rand(4096, 4096, device="cuda") @ torch.rand(4096, 4096, device="cuda") for _ in range(4)]


def before_vllm(runner, work):
    real = runner.execute_model

    def execute_model(*args, **more):
        del runner.execute_model
        work()
        return real(*args, **more)

    runner.execute_model = execute_model


@plants("launch")
def loaded(real, worker, *rest):
    busy()
    return real(worker, *rest)


@plants("launch")
def applied_twice(real, worker, output, updates, *rest):
    if updates and output.scheduled_new_reqs:
        before_vllm(worker.model_runner, worker.model_runner.req_states.apply_staged_writes)
    return real(worker, output, updates, *rest)


@plants("launch")
def settings_twice(real, worker, output, updates, changes, *rest):
    if changes and output.scheduled_new_reqs:
        before_vllm(worker.model_runner, worker.model_runner.sampler.apply_staged_writes)
    return real(worker, output, updates, changes, *rest)


@plants("launch")
def copied_in_turn(real, worker, output, *rest):
    from vllm.v1.worker.utils import copy_kv_cache_blocks_inplace

    for pair in output.kv_cache_block_copies:
        copy_kv_cache_blocks_inplace(worker.model_runner.kv_caches, worker.model_runner.kv_cache_config.num_blocks, [pair])
    output.kv_cache_block_copies = []
    return real(worker, output, *rest)


@plants("launch")
def new_text_direct(real, worker, output, *rest):
    states = worker.model_runner.req_states
    for new in output.scheduled_new_reqs:
        if (row := states.req_id_to_index.get(new.req_id)) is not None:
            states.all_token_ids._uva_buf.np[row, : len(new.prefill_token_ids)] = new.prefill_token_ids
    return real(worker, output, *rest)


@plants("launch")
def raising(real, worker, output, updates, changes, wants, vocabulary, plain, turn, *rest):
    def fail():
        raise RuntimeError("after staging")

    worker.calls = getattr(worker, "calls", -1) + 1
    if worker.calls % 13 == 7 and len(wants) > 1:
        if getattr(worker, "told", 1 - turn) == 1 - turn:
            raise RuntimeError("before vLLM")
        before_vllm(worker.model_runner, fail)
    return real(worker, output, updates, changes, wants, vocabulary, plain, turn, *rest)


@plants("look")
def told(real, worker, turn):
    answers = real(worker, turn)
    if answers:
        worker.told = turn
    return answers


@plants("launch")
def leftovers_kept(real, worker, *rest):
    runner = worker.model_runner
    for staged in (runner.req_states.all_token_ids, runner.req_states.total_len, runner.req_states.num_computed_tokens, *runner.block_tables.block_tables):
        staged.clear_staged_writes = lambda staged=staged: delattr(staged, "clear_staged_writes")
    return real(worker, *rest)


@plants("launch")
def unheld(real, worker, output, updates, changes, wants, vocabulary, plain, turn, held, *rest):
    return real(worker, output, updates, changes, wants, vocabulary, plain, turn, False, *rest)


@plants("transfer")
def slow(real, worker, *rest):
    import torch

    stream = worker.shelf[1]
    stream.wait_stream(torch.cuda.current_stream())
    with torch.cuda.stream(stream):
        busy()
    return real(worker, *rest)


@plants("transfer")
def early(real, worker, *rest):
    import torch

    host, stream, ways = worker.shelf
    stream.wait_stream(torch.cuda.current_stream())
    worker.shelf = host, torch.cuda.Stream(), ways
    try:
        return real(worker, *rest)
    finally:
        worker.shelf = host, stream, ways


def put(function, fault):
    real = globals()[function]
    globals()[function] = wraps(real)(lambda *args: fault(real, *args))


def uncopied():
    real = Blocks.arrange
    Blocks.arrange = lambda blocks, texts: real(blocks, texts) and []


def kept():
    import known

    real = known.continues
    known.continues = lambda told, own, shared: real(told, own, False)


def unguarded():
    import known

    known.complete = lambda tokens: None


for fault in FAULTS:
    if fault in PLANTS:
        put(*PLANTS[fault])
    elif fault in ("uncopied", "kept", "unguarded"):
        globals()[fault]()
    else:
        raise SystemExit(f"nobody knows the fault {fault}")
