# A question guesses only where it pays

`worthwhile gain trial often guesser` lets a question's guess out if its length times the question's own share of right guesses exceeds `gain` percent of a token, or before `trial` tokens were tried. So `gain` 100 asks for more than one right token on average, and 0 stops only those never right. After `often` calls all may guess for one call; `second_chance` makes that try longer. `earning` decides for a whole call.

A guess goes out if its length times the question's own part of right guesses so far is more than `gain` percent of a token.

* **`gain`** is what a check has to bring on top of the token it gives anyway. `100` is more than one right guess on average. It fits an engine whose calls overlap: there a question with a guess sits out the next call, in which it would have got a token without one. Without overlap a smaller gain fits. `0` stops only questions that have never guessed right.
* **`trial`** is how many tokens a question may guess before the rule applies to it.
* **`often`** is how many calls the rule holds before all may guess once more. So a text that begins to repeat itself later gets another chance.

## What it doesn't do

* The length times the part of right guesses is an estimate. It is a little too high for long guesses, because a guess only counts if all before it are right too.
* It goes by a question's whole count, so it notices slowly when a text changes.
* The guesser inside is asked at every call. That costs its search, but no work on the card.

It has not run in an engine yet.
