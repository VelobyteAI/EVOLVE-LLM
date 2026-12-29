# A moving budget, proven questions first

`adaptive_priority` is `priority_budget` with a budget between `min_b` and `max_b` that follows the average hit rate, slower with a higher `alpha`. First come questions with `high_pct` percent right, then those with `min_pct` or under `trial` tokens. A guess that doesn't fit is dropped whole, so with `min_b` shorter than a guess, guessing can end for good. In `rests_in_order` replies still in a call use up room too.
