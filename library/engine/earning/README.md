# Guesses that have to earn their place

`earning` lets all guesses of a call out, or none. They always go if the questions with a guess feed at most `free` tokens, guesses included, or none has tried before; prompts don't count. Above that the tokens expected to be right must exceed `share` percent of the questions with a guess that have tried. After `often` silent calls it tries once more. Raising `share` means fewer guesses, `often` longer silences.

`earning_all` is `earning` with a higher bar: `share` percent is taken of all questions in the list that may guess, also those without a guess, instead of only those with a guess that have tried. So a few good guesses among many questions aren't enough, and the bar rises with the list. `free` and `often` work as there: small calls always go, and after `often` silent calls all guesses go out once.

## What is counted

* **Tokens fed:** for each question with a guess, the length of the guess and one token more.
* **Tokens expected to be right:** for each question with a guess, its length times the question's own share of right guesses so far. A question that hasn't tried yet adds nothing.

With `often` at `0` neither of the two is ever silent.

## What it doesn't do

* It goes by a question's whole count. A question that starts to repeat itself late needs a while until the rule sees it.
* It decides for all at once. So the first guess of a new question can be held back because of the others, and a bad guess goes out along with good ones.
* It doesn't see how many tokens the call has in all, nor which questions get a place in it.
* The guesser inside is asked every time, also in a silence.
