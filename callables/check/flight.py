import multiprocessing
import random
import select
import sys
from ctypes import CDLL, byref, c_uint32

LATER, FAILED = 0x80000000, 0xFFFFFFFF


def words(values):
    return (c_uint32 * len(values))(*values)


def opened(library, config, limits):
    code = CDLL(library)
    code.callable_collect.restype = code.callable_submit.restype = code.callable_step.restype = c_uint32
    offers = words([0, 0])
    if code.callable_open(config, len(config), words(limits), 3, offers, 2):
        sys.exit("callable_open failed")
    return code


def plan(limits, seed):
    random.seed(seed)
    steps, sizes = [], [0] * limits[0]
    for _ in range(200):
        batch, before = [], list(sizes)
        for sequence in random.sample(range(limits[0]), random.randint(1, limits[0])):
            source = random.choice([sequence, sequence, sequence, random.randrange(limits[0])])
            keep = random.choice([0, before[source], before[source], random.randint(0, before[source])])
            if keep + 12 > limits[1]:
                keep = 0
            tokens = [random.randrange(limits[2]) for _ in range(random.choice([1, 1, 2, 3, 12]))]
            chosen = keep and random.random() < 0.5
            batch.append((sequence, source, keep, tokens, chosen))
            sizes[sequence] = keep + len(tokens)
        steps.append(batch)
    return steps


def flatten(batch, first):
    out = []
    for sequence, source, keep, tokens, chosen in batch:
        head = first(source, keep) if chosen else tokens[0]
        out += [sequence, source, keep, len(tokens), 0, len(tokens), head, *tokens[1:]]
    return words(out), sum(len(tokens) for *_, tokens, _ in batch)


def alone(library, config, limits, steps, out):
    code, known, results = opened(library, config, limits), {}, []
    for batch in steps:
        flat, want = flatten(batch, lambda source, keep: known[source][keep - 1])
        answers = (c_uint32 * want)()
        if code.callable_step(0, flat, len(flat), answers, want):
            sys.exit("callable_step failed")
        results.append(list(answers))
        at, before = 0, dict(known)
        for sequence, source, keep, tokens, _ in batch:
            known[sequence] = before.get(source, [])[:keep] + answers[at : at + len(tokens)]
            at += len(tokens)
    code.callable_close()
    out.send(results)


def together(library, config, limits, steps, window, out):
    code, later, results = opened(library, config, limits), c_uint32(), {}
    watch = code.callable_begin(byref(later))
    if watch < 0 or not later.value:
        sys.exit("it cannot name later tokens")
    sent = 0
    while len(results) < len(steps):
        if sent < min(len(steps), len(results) + window):
            flat, want = flatten(steps[sent], lambda source, keep: LATER + keep)
            if code.callable_submit(sent, 0, flat, len(flat), want):
                sys.exit("the callable died")
            sent += 1
            continue
        ticket, count, answers = c_uint32(), c_uint32(), (c_uint32 * 4096)()
        state = code.callable_collect(byref(ticket), byref(count), answers, 4096)
        if state == FAILED:
            sys.exit("the callable died")
        if state:
            results[ticket.value] = list(answers[: count.value])
        elif not select.select([watch], [], [], 60)[0]:
            sys.exit("no answer came")
    code.callable_close()
    out.send([results[i] for i in range(len(steps))])


def run(work, *args):
    here, there = multiprocessing.Pipe(duplex=False)
    child = multiprocessing.Process(target=work, args=(*args, there))
    child.start()
    there.close()
    try:
        result = here.recv() if here.poll(300) else None
    except EOFError:
        result = None
    child.join(5)
    return result


if __name__ == "__main__":
    library, config, limits = sys.argv[1], open(sys.argv[2], "rb").read(), [int(word) for word in sys.argv[3:6]]
    steps = plan(limits, 7)
    failing = len(sys.argv) > 6
    one = run(alone, library, config, limits, steps)
    good = one is not None and failing == any(FAILED in answers for answers in one)
    for window in (len(steps), 2):
        many = run(together, library, config, limits, steps, window)
        same = good and one == many
        print(f"{'ok  ' if same else 'FAIL'} flight {len(steps)} calls, up to {window} at once")
        good = good and same
    sys.exit(not good)
