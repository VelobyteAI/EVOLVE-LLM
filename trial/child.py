import array, json, os, socket, sys, time, zlib

name, place = sys.argv[1:3]
if os.path.exists(f"{place}/{name}.dead"):
    sys.exit(1)
line = socket.socket(fileno=os.dup(0))


def words(count):
    data = bytearray()
    while len(data) < 4 * count:
        got = line.recv(4 * count - len(data))
        if not got:
            sys.exit(0)
        data += got
    return array.array("I", bytes(data)).tolist()


def reply(status, answer):
    line.sendall(array.array("I", [status, len(answer), *answer]).tobytes())


sequences, longest, vocabulary, size = words(4)
data = bytearray()
while len(data) < size:
    data += line.recv(size - len(data))
menu = json.dumps({"temperature": {"form": "number", "state": "same"}, "seed": {"form": "number", "state": "same"}}).encode()
reply(0, [1, 0, 0, sequences, 64, len(menu), *menu])
with open(f"{place}/{name}.pid", "w") as file:
    file.write(str(os.getpid()))
texts, steps = {}, open(f"{place}/{name}.steps", "a")
while True:
    mode, size = words(2)
    batch, at, entries = words(size), 0, []
    while at < len(batch) and batch[at] != 0xFFFFFFFF:
        head = batch[at:at + 6]
        at += 6 + head[3]
        entries.append((*head, batch[at - head[3]:at]))
    given, at = [], at + 1
    for _ in entries:
        count = batch[at] if at < len(batch) else 0
        given.append(batch[at + 1:at + 1 + count])
        at += 1 + count
    before, answers = {k: list(v) for k, v in texts.items()}, []
    for (sequence, source, keep, count, draw, want, tokens), setting in zip(entries, given):
        whole = before.get(source, [])[:keep]
        if len(whole) != keep or draw:
            sys.exit(f"{name}: {source} holds {len(before.get(source, []))} tokens and not {keep}")
        whole += tokens
        chosen = {}
        i = 0
        while i < len(setting):
            chosen[setting[i]] = bytes(setting[i + 2:i + 2 + setting[i + 1]])
            i += 2 + setting[i + 1]
        way = repr(sorted(chosen.items())) if 0 in chosen else ""
        answers += [zlib.crc32(repr((way, whole[:min(end, 150)], whole[max(0, end - 3):end])).encode()) % 2000 + 1000 for end in range(len(whole) - want + 1, len(whole) + 1)]
        texts[sequence] = whole
    time.sleep(0.012)
    print(len(entries), file=steps, flush=True)
    reply(0, answers)
