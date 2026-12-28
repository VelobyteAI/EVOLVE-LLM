import json
import random
from array import array
from itertools import chain, count
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as Made

from stand_in import LENGTH, TEXTS, VOCABULARY, Lines, choice, told
import serve
import stream
from counts import Counts

MANY = 24


def play(seed, window, **more):
    dice, lines = random.Random(seed), Lines(**more)
    got, wanted, texts = lines.got, {}, [[] for _ in range(TEXTS)]
    for call in range(150):
        words, answers, before = [], [], [text[:] for text in texts]
        for sequence in dice.sample(range(TEXTS), dice.randint(1, TEXTS)):
            source = sequence if dice.random() < 0.7 else dice.randrange(TEXTS)
            keep = dice.choice((0, len(before[source]), len(before[source]), dice.randint(0, len(before[source]))))
            tokens, draw = [dice.randrange(VOCABULARY) for _ in range(dice.choice((1, 1, 2, 12)))], dice.choice((0, 0, 3))
            keep = 0 if keep + len(tokens) + draw > LENGTH else keep
            asked = tokens[:]
            if keep and source == sequence and keep == len(before[source]) and dice.random() < 0.6:
                tokens[0], asked[0] = choice(before[source]), serve.LATER + keep
            texts[sequence], chosen = told(before[source][:keep], tokens, draw)
            words += [sequence, source, keep, len(tokens), draw, draw + 1, *asked]
            answers += chosen[-draw - 1 :]
        wanted[call] = answers
        lines.step(0, array("I", words))
        lines.settle(window - 1)
    counted = lines.close()
    wrong = [call for call in wanted if got[call] is None or got[call][: len(wanted[call])] != wanted[call]]
    assert not wrong, f"{len(wrong)} of {len(wanted)} calls are answered wrongly, the first is {wrong[0]}"
    return counted


def chats(seed, **more):
    dice, lines = random.Random(seed), Lines(again=True, **more)
    left, live, out, later = 60, {}, {}, 0
    while left or live:
        for place in range(TEXTS):
            if place not in live and left and dice.random() < 0.3:
                text = [dice.randrange(VOCABULARY) for _ in range(dice.choice((5, 20, 45)))]
                live[place], left = Made(text=text, start=len(text), most=len(text) + dice.randint(2, 15), out=False, told=False), left - 1
        for new in (True, False):
            if rows := [place for place, chat in live.items() if not chat.out and chat.told != new]:
                words = []
                for place in rows:
                    text, live[place].out = live[place].text, True
                    words += [place, place, 0, len(text), 0, 1, *text] if new else [place, place, len(text) - 1, 1, 0, 1, text[-1]]
                number = next(lines.numbers)
                lines.numbers = count(number)
                out[number] = rows
                lines.step(0, array("I", words))
        lines.settle(max(0, len(lines.open) - 1))
        for number in [number for number in out if number in lines.got]:
            answers = lines.got.pop(number)
            for place, answer in zip(out.pop(number), answers):
                chat, chat.out = live[place], False
                if answer == serve.AGAIN:
                    later += 1
                    continue
                assert answer == choice(chat.text), "a chat gets another answer"
                chat.text, chat.told = [*chat.text, answer], True
                if len(chat.text) >= chat.most:
                    del live[place]
                    lines.step(0, array("I", [place, place, 0, 0, 0, 0]))
    return lines.close() | dict(later=later)


def rides(seed, **more):
    dice, lines = random.Random(seed), Lines(again=True, texts=MANY, **more)
    left, live, out, calls, back, silent, told = 120, {}, {}, count(), [], 0, 0
    lines.numbers = calls
    while left or live:
        for place in range(MANY):
            if place not in live and place not in back and left:
                text = [dice.randrange(VOCABULARY) for _ in range(dice.choice((5, 45, 45, 45)))]
                live[place], left = Made(text=text, most=len(text) + dice.randint(2, 15), out=0, void=False, anew=True), left - 1
        if len(lines.open) < 2 and (rows := [place for place, chat in live.items() if chat.out < 2 and not chat.void and len(chat.text) + chat.out < chat.most]):
            words = [word for place in back for word in (place, place, 0, 0, 0, 0)]
            back.clear()
            for place in rows:
                chat = live[place]
                text, end = chat.text, len(chat.text)
                words += [place, place, end, 1, 0, 1, serve.LATER + end] if chat.out else [place, place, 0, end, 0, 1, *text] if chat.anew else [place, place, end - 1, 1, 0, 1, text[-1]]
                chat.out, chat.anew = chat.out + 1, False
            number = next(calls)
            lines.numbers = chain([number], calls)
            out[number] = [(place, live[place]) for place in rows]
            lines.step(0, array("I", words))
        elif not lines.got:
            lines.settle(max(0, len(lines.open) - 1))
        for number in [number for number in out if number in lines.got]:
            for (place, chat), answer in zip(out.pop(number), lines.got.pop(number)):
                chat.out -= 1
                chat.void = answer == serve.AGAIN and chat.out > 0
                chat.anew = chat.anew or answer == serve.AGAIN
                if answer != serve.AGAIN:
                    assert answer == choice(chat.text), "a chat gets another answer"
                    chat.text = [*chat.text, answer]
                if len(chat.text) >= chat.most and not chat.out:
                    del live[place]
                    back.append(place)
            silent, told = max(silent, lines.ours.counted["rounds"] - told), lines.ours.counted["rounds"]
    assert silent <= 4, f"for {silent} rounds nobody is told anything"
    return lines.close() | dict(silent=silent)


def fails(at, inside):
    lines = Lines(again=True)
    engine, steps = lines.ours.engine, count()
    whole, name = (engine.step_fn, "step_fn") if inside else (engine.preprocess_add_request, "preprocess_add_request")

    def once(*given):
        if next(steps) == at:
            raise RuntimeError("planted")
        return whole(*given)

    setattr(engine, name, once)
    for call in range(4):
        for place in range(TEXTS):
            lines.ours.hold([(place, place, 0, 0)])
        lines.step(0, array("I", [word for place in range(TEXTS) for word in (place, place, 0, 3, 0, 1, call, place, 7)]))
        lines.settle(1)
    lines.close()
    failed = [call for call, words in lines.got.items() if words is None]
    assert len(failed) == 1 and all(words[place] == choice([call, place, 7]) for call, words in lines.got.items() if words for place in range(TEXTS) if words[place] != serve.AGAIN)
    assert not lines.ours.open and not any(stream.untold for stream in lines.ours.names.values()), "a call that failed is still waited for"


def wakes(quiet):
    stream.QUIET = quiet
    lines, text = Lines(again=True), [1, 2, 3]
    lines.step(0, array("I", [0, 0, 0, 3, 0, 1, *text]))
    lines.settle(0)
    text.append(lines.got[0][0])
    lines.step(0, array("I", [1, 1, 0, 1, 0, 1, 7]))
    lines.settle(0)
    counted = dict(lines.ours.counted)
    ready = [choice(text)]
    lines.step(0, array("I", [0, 0, 3, 2, 0, 2, text[-1], *ready]))
    lines.settle(0)
    assert lines.got[2][:2] == [*ready, choice(text + ready)], "a reply that was at rest goes on with another token"
    return counted["rested"], lines.ours.counted["woken"], lines.ours.counted["texts"] - counted["texts"]


def writes(times):
    with TemporaryDirectory() as folder:
        lines = Lines(again=True, counts=Counts(f"{folder}/counts", times))
        for word in (1, 2, 3):
            text = [5, 6, word]
            lines.step(0, array("I", [0, 0, 0, 3, 0, 1, *text]))
            for _ in range(4):
                lines.settle(0)
                text.append(choice(text))
                lines.step(0, array("I", [0, 0, len(text) - 1, 1, 0, 1, text[-1]]))
        lines.close()
        lines.ours.write()
        said = json.loads(Path(folder, "counts").read_text())
    return said, sum(said.get("unasked_ms", {}).values()), sum(said.get("round_ms", {}).values())


assert "round_ms" not in writes(False)[0]
said, asked, rounds = writes(True)
assert asked == 12 and 0 < rounds < said["rounds"], f"{asked} times a reply was asked for again, and {rounds} of {said['rounds']} rounds have a length"
print("ok   the counts say how long rounds take and replies go unasked")
usual = stream.QUIET
assert wakes(usual) == (0, 0, 0), "a reply that goes on is laid to rest"
rested, woken, texts = wakes(0)
assert rested and woken == texts == 1, f"a reply that goes on after resting takes {texts} texts, though its tokens were ready"
stream.QUIET = usual
print("ok   a reply rests by the clock, and what it told before it rested is not computed again")
for at in range(1, 4):
    fails(at, True)
    fails(at + TEXTS, False)
print("ok   a call that fails is over, and the others get their answers")
for name, more in {"as they come": {}, "laid to rest at once": dict(quiet=0), "3 at once": dict(running=3), "from host memory": dict(away=3), "each call apart": dict(apart=True), "each call apart and late": dict(apart=True, late=True),
                   "all of it": dict(apart=True, late=True, away=3, running=3), "all of it in little memory": dict(apart=True, late=True, away=3, running=3, room=20)}.items():
    stream.QUIET = more.pop("quiet", usual)
    for window in (150, 2):
        counted = [play(seed, window, **more) for seed in range(6)]
        print(f"ok   {name}, up to {window} calls: {sum(one['rounds'] for one in counted)} rounds, {sum(one['chosen'] for one in counted)} tokens", flush=True)
    counted = [chats(seed, **more) for seed in range(6)]
    assert sum(one["later"] for one in counted), "no prompt was told later"
    print(f"ok   {name}, chats whose prompts are told later: {sum(one['rounds'] for one in counted)} rounds, {sum(one['later'] for one in counted)} told later", flush=True)
    counted = [rides(seed, **{key: value for key, value in more.items() if key != "room"}) for seed in range(6)]
    print(f"ok   {name}, questions that ride in the next call: {sum(one['rounds'] for one in counted)} rounds, at most {max(one['silent'] for one in counted)} without an answer", flush=True)
