# Guesses that pay, with a try that lasts

`second_chance gain trial often tries guesser` is `worthwhile` with a longer try: a guess goes out if its length times the question's hit rate exceeds `gain` percent of a token, or before `trial` tokens were tried. After `often` calls all questions may guess for `tries` calls in a row; 0 or 1 is `worthwhile`. Raising `tries` gives more chances to recover but lets more bad guesses out, raising `often` fewer.

## What to choose

* **`tries` at `1`** is exactly `worthwhile`, as is [proved](specs/Trying.antt). It fits an engine that waits for its call before it starts the next, such as [`guessing`](../guessing) or [`cut_guessing`](../cut_guessing).
* **`tries` at `2`** is for an engine that also asks about a reply whose last answer is still out, such as [`running_ahead`](../running_ahead#when-a-guess-pays) or [`rests_in_order`](../rests_in_order). There the first guess isn't sent and only keeps the reply out of a call. The second one can go out.

## What it doesn't do

* It goes by a question's whole count, as `worthwhile` does. After many wrong guesses, one right one isn't enough for it to go on, unless `gain` is 0: that can take several tries.
* All questions try at the same time.
* The guesser inside is asked every time, also when its guesses are held back.

If each guess of the guesser inside comes from the question's own text alone, that stays so, as is [proved](specs/Keeping.antt).
