# Guesses share a budget, the reliable first

`priority_budget budget high_pct min_pct trial guesser` lets at most `budget` guessed tokens into a call. Questions with `high_pct` percent right come first, then those with `min_pct` or fewer than `trial` tokens tried, each in list order; a guess that doesn't fit is dropped whole. Below `min_pct` a question never guesses again. In `rests_in_order` replies still in a call take room too, though their guess isn't sent.
