# Guesses that share one budget

A guess makes a call longer. On many cards that costs almost nothing up to a certain size of the call, and noticeably more above it. A fixed cap for each question can't use that: it's too small when one question guesses and too large when all do.

`evenly_cut total least guesser` keeps the guesses of one call at or below `total` tokens: if they are more, all are cut to one length, and what short ones leave goes to the longer. If that length would be below `least`, the first in the list get at least `least` and the last none. In `running_ahead` and `rests_in_order` replies still in a call get a part too, though their guess isn't sent, so less goes out.

## The rule

* **All guesses fit:** they go out as they are.
* **They don't:** all are cut to the same length. What a short guess leaves goes to the longer ones. A rest that can't be split evenly goes to nobody.
* **The common length would be below `least`:** the first questions in the list get at least that much, and those for which no room is left get no guess. A guess that was short by itself stays whole.

The guesser inside is asked first, with the caps from the count. So the count has to allow long guesses, for example `fixed_count 16 1`. With a small one a question alone can't use the room.

**It needs a guesser that's silent without a good match,** such as [`prompt_lookup`](../prompt_lookup) or [`self_suffix`](../self_suffix) with a shortest match of at least three tokens. Otherwise the total is split among many weak guesses.

## What to choose

* **`total`:** the largest number of tokens in a call before it gets dearer on your card, less one for each sequence, because every question feeds one token anyway. How to measure which sizes are dear is described with the [callable for vLLM](../../../callables/vllm/README.md#sizes-to-capture).
* **`least`:** `1` where a guess costs nothing but the tokens it feeds. `3` for [`running_ahead`](../running_ahead): there a question with a guess sits out the next call, so a guess of one or two tokens costs more than it can bring.

## What it doesn't do

* **It doesn't know which guesses go out.** In `running_ahead` a question that is going ahead is asked for a guess, too. If it has one, it waits, and its guess isn't in this call. The tokens it was given stay unused. So the call can be smaller than `total`, never larger.
* **It doesn't weigh whether a guess is good.** For that there are [`worthwhile`](../worthwhile) and [`earning`](../earning). [`budget_guesser`](../budget_guesser) has a budget and weighs, too, but serves the questions in the order of the list until the budget is used up, where `evenly_cut` gives all the same length.
* **It doesn't fit [`labelled`](../labelled) yet.** The words of a cut guess still come only from the question's own text, as [`apart`](../apart) asks. This is proved for `last_match` and `sure_match`. But the length depends on the others, and `labelled` asks for a guesser where it doesn't.

It has run with a model around [`sure_match`](../sure_match). That guesser's weak matches let nearly every question guess, and the budget brought nothing there.
