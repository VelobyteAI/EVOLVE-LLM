# Guesses share a budget, the reliable first

`priority_budget budget high_pct min_pct trial guesser` lets at most `budget` guessed tokens into a call. Questions with `high_pct` percent right come first, then those with `min_pct` or fewer than `trial` tokens tried, each in list order; a guess that doesn't fit is dropped whole. Below `min_pct` a question gets none, and its rate can't recover. `budget_whole` has the same limits without the order.
