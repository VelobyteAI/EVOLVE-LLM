# Guesses that pay, with a try that lasts

`second_chance gain trial often tries guesser` is `worthwhile` with a longer try: a guess goes out if its length times the question's hit rate exceeds `gain` percent of a token, or before `trial` tokens were tried. After `often` calls all questions may guess for `tries` calls in a row. `tries` 1 is `worthwhile`; take 2 in `running_ahead`, where a try of one call is lost. Long tries cost more if texts never repeat.

## What to choose

* **`tries` at `1`** is exactly `worthwhile`, as is proved. It fits an engine that waits for its call before it starts the next, such as [`guessing`](../guessing) or [`cut_guessing`](../cut_guessing).
* **`tries` at `2`** is for an engine that sends the next call while one is out, for the same question. It asks for a guess while the last answer is still out, and can send one only at the next ask. A try of one call would be over by then.

A longer try costs more where the text never repeats itself: a call without a new token for each question that sits one out, and the check of a wrong guess.

## What it doesn't do

* It goes by a question's whole count, as `worthwhile` does. After many wrong guesses, one right one isn't enough for it to go on: that can take several tries.
* All questions try at the same time.
* The guesser inside is asked at every call, also when its guesses are held back.

If each guess of the guesser inside comes from the question's own text alone, that stays so, as is proved. It has not run with a model yet.
