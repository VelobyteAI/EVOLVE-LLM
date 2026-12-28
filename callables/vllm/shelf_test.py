import random
from array import array

from stand_in import LENGTH, TEXTS, VOCABULARY, Lines, choice
import serve

CHATS, STORE = 15, 1


def word(dice, size):
    return [dice.randrange(VOCABULARY) for _ in range(size)]


def turns(seed, places, ahead):
    dice, lines = random.Random(seed), Lines(places=places)
    texts, asked, seats, rests, number, back, lost, came = {}, {}, [None] * TEXTS, {}, -1, 0, 0, 0
    for _ in range(300):
        chat = dice.choice([chat for chat in range(CHATS) if chat not in seats])
        seat = dice.randrange(TEXTS)
        old, words, notes = seats[seat], [], []
        if old is not None:
            place = old % places
            rests = {name: spot for name, spot in rests.items() if spot != place} | {old: place}
            notes += [1, 0, seat, STORE, place]
        text = texts.get(chat, [])
        prompt = text[: len(asked.get(chat, []))] + word(dice, dice.randint(2, 9))
        if len(prompt) + 6 > LENGTH:
            prompt = word(dice, 5)
            rests.pop(chat, None)
            asked.pop(chat, None)
        notes += [2, 0, STORE, chat % places]
        found = lines.ours.counted["recalled"]
        lines.step(0, array("I", [seat, seat, 0, len(prompt), 0, 1, *prompt, serve.FAILED, 0, *notes]))
        number += 1
        assert len(lines.open) == 1 + ahead or not ahead or number < 2, "a save waits for the calls before it"
        came += chat in asked
        lost += len(asked[chat]) if chat in asked and lines.ours.counted["recalled"] == found else 0
        if chat in rests:
            back += 1
            assert lines.ours.counted["recalled"] == found + 1, "a chat that rested is read anew"
        seats[seat], texts[chat], asked[chat] = chat, [*prompt, choice(prompt)], prompt
        lines.settle(ahead)
        assert None not in lines.got.values(), "a call fails"
        wrong = lines.got.get(number)
        assert wrong is None or wrong[0] == texts[chat][-1], "a chat gets another answer"
    resting = {place for _, place in lines.ours.shelf.texts}
    assert resting <= set(range(places)) and lines.ours.counted["saved"] == lines.made, "a text rests where nobody put it"
    counted = lines.close()
    assert (counted["back"], counted["reread_tokens"]) == (came, lost) and (lost > 0) == (places < CHATS) == (counted["reread"] > 0), f"{came} chats came back and {lost} of their tokens were lost, but the counts say {counted}"
    lines.leave()
    lines.ours.part(at_once=True)
    assert not lines.ours.shelf.texts and not lines.ours.names, "the next worker finds texts of this one"
    return back


def crowds():
    lines, texts = Lines(room=TEXTS * 2 + 2, places=TEXTS), [[place, *range(15)] for place in range(TEXTS)]
    lines.step(0, array("I", [word for place, text in enumerate(texts) for word in (place, place, 0, 16, 0, 1, *text)]))
    lines.settle(0)
    for place in range(TEXTS):
        lines.step(0, array("I", [place, place, 0, 0, 0, 0, serve.FAILED, 0, 1, 0, place, STORE, place]))
    lines.settle(0)
    rested = len(lines.ours.shelf.blocks)
    lines.step(0, array("I", [word for place in range(TEXTS) for word in (place, place, 0, 16, 0, 1, 99, place, *range(14))]))
    lines.ours.turn()
    gone = lines.ours.counted["gave_way"]
    lines.settle(0)
    lines.close()
    assert rested == TEXTS and gone >= TEXTS - 1, f"{gone} of {rested} resting texts give way at once to {TEXTS} new ones, which need the room of {TEXTS - 1}"


crowds()
print("ok   resting texts give way to all that wait, not only to the first")
for places in (CHATS, 4):
    for ahead in (0, 1):
        back = sum(turns(seed, places, ahead) for seed in range(6))
        assert back > 100
        print(f"ok   {CHATS} chats on {TEXTS} places, {places} may rest, {ahead} calls still open: {back} came back and went on from their own state", flush=True)
