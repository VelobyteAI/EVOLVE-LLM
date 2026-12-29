# A question guesses only where it pays

`worthwhile gain trial often guesser` lets a question's guess out if its length times the question's own share of right guesses exceeds `gain` percent of a token, or before `trial` tokens were tried. So `gain` 100 asks for more than one right token on average, and 0 stops only those never right. After `often` calls all may guess for one call; `second_chance` makes that try longer. `earning` decides for a whole call.

## What to choose

* **`gain`** is what a check has to bring on top of the token it gives anyway. `100` fits an engine in which a reply with a guess sits out a call, such as [`running_ahead`](../running_ahead#when-a-guess-pays) or [`rests_in_order`](../rests_in_order). Where calls don't overlap, as in [`cut_guessing`](../cut_guessing), a smaller gain fits.
* **`often`** gives a text that begins to repeat itself later another chance.

## What it doesn't do

* The length times the share of right guesses is an estimate. It can be too high for a guess that is longer than the earlier ones, because a guessed token only counts if all before it are right too.
* It goes by a question's whole count, so it notices slowly when a text changes.
* The guesser inside is asked every time, also when its guesses are held back.
