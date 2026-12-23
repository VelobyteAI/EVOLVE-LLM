# Guesses that have to earn their place

A guess that's right saves a call. A guess that's wrong still makes the call longer, for every question in it. With a few sequences that costs almost nothing, with a full batch it can cost more than it brings. `earning` stands around any guesser and decides for the whole call: all guesses go out, or none.

## The rule

* If the questions with a guess feed at most `free` tokens together, the guesses go out.
* Above that, the tokens expected to be right have to exceed `share` percent of the number of questions with a guess. What is expected of a question is the length of its guess times its own part of right guesses so far. Questions that haven't tried yet don't count either way.
* After `often` silent calls the guesses go out once more, whatever is expected.

## What to choose

* **`free`** is how many tokens a call can check for about the price of a call without guesses. `40` fits a card with compiled graphs for checks. `0` always weighs, for a card where every check is dear.
* **`share`** is how much longer a full call with guesses takes, in percent. `50` if it takes half as long again.
* **`often`** is how long a silence can last. `16` notices sooner that a text began to repeat itself, `64` tries less often in vain.

## What it doesn't do

* It goes by a question's whole count. A question that starts to repeat itself late needs a while until the rule sees it.
* A new question that joins during a silence waits for its first guess until the next try, at most `often` calls, unless every question with a guess is new.
* The guesser inside is asked at every call, also in a silence. That costs its search, but no work on the card.
