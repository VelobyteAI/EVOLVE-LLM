# Guesses that share one budget

`evenly_cut total least guesser` keeps the guesses of one call at or below `total` tokens: if they are more, all are cut to one length, and what short ones leave goes to the longer. If that length would be below `least`, the first in the list get at least `least` and the last none. Raising `least` means fewer but longer guesses. It looks at no hit rates; `budget_trim` serves the first in full instead.

## The rule in detail

* A rest that can't be split evenly goes to nobody.
* A guess that is shorter than `least` by itself stays whole. It can still go out when a longer one before it has found no room.
* The guesser inside is asked first, with the caps it is given. So the count has to allow long guesses, for example `fixed_count 16 1`. With a small one a question alone can't use the room.

[The examples](specs/Examples.antt) compute each case.

**Take a guesser that's silent without a good match,** such as [`prompt_lookup`](../prompt_lookup) or [`self_suffix`](../self_suffix) with a shortest match of at least three tokens. Otherwise the total is split among many weak guesses.

## What to choose

* **`total`** counts the guessed tokens alone. Each question feeds at least one more, so take off one for each sequence from the size that a call should keep to. How to find such a size is described with the [callable for vLLM](../../../callables/vllm/README.md#sizes-to-capture).
* **`least`:** `1` where a guess costs nothing but the tokens it feeds, as in [`cut_guessing`](../cut_guessing). `3` for [`running_ahead`](../running_ahead#when-a-guess-pays) and [`rests_in_order`](../rests_in_order): there a reply with a guess sits out a call, so a guess of one token brings no more than none, and one of two only if both are right.

## What it doesn't do

* **It doesn't know which guesses go out.** An engine may ask about questions that then sit the call out, or drop a guess. The tokens these were given stay unused. So the guesses of a call can be fewer than `total`, never more.
* **It doesn't weigh whether a guess is good.** For that there are [`worthwhile`](../worthwhile) and [`earning`](../earning). [`budget_guesser`](../budget_guesser) has a budget and weighs, too.
* **It doesn't fit [`labelled`](../labelled).** The words of a cut guess still come only from the question's own text, as [`apart`](../apart) asks. This is proved for `last_match` and `sure_match`. But the length depends on the others, and `labelled` asks for a guesser where it doesn't.
