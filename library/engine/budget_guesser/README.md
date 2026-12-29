# A fixed budget for the guesses of a call

`budget_whole` lets guesses through in list order while they fit into `budget` tokens a call; one that doesn't fit is dropped whole, and a shorter one behind it can still go. A question that has tried `trial` tokens with under `min_rate` percent right gets none, and then its rate can't recover; `min_rate` 0 turns that off. Raising `budget` lets more questions guess, raising `trial` judges them later.

`budget_trim` is `budget_whole`, but the guess that no longer fits into `budget` is cut to the room that is left instead of dropped. So the budget is used up if the guesses are long enough, but the first questions can take all of it, and the last guess may be very short. `min_rate` and `trial` work as there. `evenly_cut` shares the room evenly instead, but looks at no hit rates.
