# Guesses that have to earn their place

A guess that's right saves a call. A guess that's wrong still makes the call longer, for every question in it. With a few sequences that costs almost nothing, with a full batch it can cost more than it brings. `earning` and `earning_all` stand around any guesser and decide for the whole call: all guesses go out, or none.

`earning` lets all guesses of a call out, or none. They always go if the questions with a guess feed at most `free` tokens, guesses included, or none has tried before; prompts don't count. Above that the tokens expected to be right must exceed `share` percent of the questions with a guess that have tried. After `often` silent calls it tries once more. Raising `share` means fewer guesses, `often` longer silences.

`earning_all` is `earning` with a higher bar: `share` percent is taken of all questions in the list that may guess, also those without a guess, instead of only those with a guess that have tried. So a few good guesses among many questions aren't enough, and the bar rises with the list. `free` and `often` work as there: small calls always go, and after `often` silent calls all guesses go out once.

## The rule

* If the questions with a guess feed at most `free` tokens together, the guesses go out.
* Above that, the tokens expected to be right have to exceed `share` percent of a number of questions. What is expected of a question is the length of its guess times its own part of right guesses so far. A question that hasn't tried yet adds nothing to the expectation. If none has tried, the guesses go out.
* After `often` silent calls the guesses go out once more, whatever is expected.

The two differ in the questions they count:

* **`earning`** counts those that have a guess now and have tried before. It fits an engine in which a guess costs only the tokens it feeds.
* **`earning_all`** counts all that were allowed to guess, also those without a guess now. It fits an engine in which guesses hold up the whole call, for example one that starts the next call early as long as nobody guesses.

## What to choose

* **`free`** is how many tokens a call can check for about the price of a call without guesses. `40` fits a card with compiled graphs for checks. `0` always weighs, for a card where every check is dear.
* **`share`** is how much longer a full call with guesses takes, in percent. `50` with a guesser that always guesses, like `last_match`. `25` with one that stays silent without a match, like `sure_match`: its guesses are fewer, and so is their cost.
* **`often`** is how long a silence can last. `16` notices sooner that a text began to repeat itself, `64` tries less often in vain. `1` is for an engine that asks the guesser only now and then. `0` would never be silent.

These values come from a simulation with 26 short recorded replies and the measured prices of calls on one card. In it `sure_match` alone was at least about as good as with `earning` around it, for every text. So measure on your own card and texts whether it earns its own place there.

## What it doesn't do

* It goes by a question's whole count. A question that starts to repeat itself late needs a while until the rule sees it.
* A new question that joins during a silence waits for its first guess until the next try, at most `often` calls, unless every question with a guess is new.
* It doesn't see how many tokens the call has in all, nor which questions get a place in it.
* The guesser inside is asked at every call, also in a silence. That costs its search, but no work on the card.
