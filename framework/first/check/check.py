"""check.py IMAGE NAME KIND REFERENCE CONFIG: plays the loads and says in words what the part NAME does to the engine in IMAGE.
REFERENCE holds the counts of the engine without the part. If it isn't there yet, this engine becomes the reference."""
import json
import sys
from pathlib import Path

from play import play

LOADS = [("same", 63, 16, "a question was asked three times"), ("beside", 64, 16, "long prompts came in beside short questions"),
         ("mix", 64, 16, "short and long questions came together"), ("edits", 64, 16, "texts were being rewritten"), ("chats", 44, 16, "chats went on"),
         ("even", 16, 16, "there were as many clients as sequences"), ("even", 1, 1, "one client was alone")]
SECONDS = 10
STANDS_STILL, READ_AGAIN, CLEARLY = 20, 5, 1.25


def faults(now, was, alone, kind):
    if now["ended"] is not None:
        yield "the worker ended by itself"
    elif now["broken"]:
        yield "replies broke off"
    if now["pause"] > STANDS_STILL:
        yield "a reply stood still for a long time"
    if now["again"] > READ_AGAIN:
        yield "prompts were read again and again"
    if alone and kind != "guesser" and was["through"] and not now["through"]:
        yield "not one guess got through"


def notes(now, was, alone, kind):
    if alone and kind == "guesser" and was["through"] and not now["through"]:
        yield "not one of its guesses was right"
    elif now["share"] * CLEARLY < was["share"]:
        yield "clearly fewer guesses were right than without it"
    if now["calls"] > CLEARLY * was["calls"]:
        yield "replies took clearly more calls than without it"


def main(image, name, kind, reference, config):
    reference, config = Path(reference), json.loads(Path(config).read_text())
    before = json.loads(reference.read_text()) if reference.exists() else None
    counts, flagged, noted = [], False, False
    for number, (load, clients, sequences, when) in enumerate(LOADS):
        def once():
            return play(image, load, clients, sequences, SECONDS, config)

        now = once()
        counts.append(now)
        was, alone = before[number] if before else now, clients == 1
        found = list(faults(now, was, alone, kind))
        # one play can be chance, so a fault counts if any shows again in one of two more
        if found and any(list(faults(once(), was, alone, kind)) for _ in range(2)):
            flagged = True
            print(f"FLAG {name}: {' and '.join(found)} when {when}", flush=True)
        elif found:
            print(f"once only {name}: {' and '.join(found)} when {when}", flush=True)
        for note in notes(now, was, alone, kind) if load != "same" else ():
            noted = True
            unsuited = "; the text may not suit this guesser" if kind == "guesser" and "guesses" in note else ""
            print(f"note {name}: {note} when {when}{unsuited}", flush=True)
    if not before:
        if flagged:
            raise SystemExit(f"NO REFERENCE: {name} is flagged itself, so nothing can be compared with it")
        reference.write_text(json.dumps(counts))
    print(f"{name}: {'flagged' if flagged else 'only noted' if noted else 'nothing to remark'}", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
