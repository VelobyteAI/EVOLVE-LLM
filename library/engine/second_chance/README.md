# Guesses that pay, with a try that lasts

`second_chance gain trial often tries guesser` is [`worthwhile`](../worthwhile) with one more argument. `worthwhile` stops the guesses of a question that don't pay, and after `often` calls it lets all questions guess once more. Here that try lasts for `tries` calls in a row. `gain`, `trial` and `often` mean what they mean there.

## What to choose

* **`tries` at `1`** is exactly `worthwhile`, as is proved. It fits an engine that waits for its call before it starts the next, such as [`guessing`](../guessing) or [`cut_guessing`](../cut_guessing).
* **`tries` at `2`** is for an engine with two calls going for the same question, such as [`running_ahead`](../running_ahead). It asks for a guess while the last answer is still out, and can send one only at the next ask. A try of one call would be over by then.

A longer try costs more where the text never repeats itself: a call without a new token for each question that sits one out, and the check of a wrong guess.

## What it doesn't do

* It goes by a question's whole count, as `worthwhile` does. After many wrong guesses, one right one isn't enough for it to go on: that can take several tries.
* All questions try at the same time.
* The guesser inside is asked at every call, also when its guesses are held back.

If each guess of the guesser inside comes from the question's own text alone, that stays so, as is proved. It has not run with a model yet.
