# A moving budget, proven questions first

`adaptive_priority` is `priority_budget` with a budget that starts halfway between `min_b` and `max_b` and follows the average hit rate, slower with a higher `alpha`. First come questions with `high_pct` percent right, then those with `min_pct` or under `trial` tried tokens, others never. A guess that doesn't fit is dropped whole, so with `min_b` shorter than a guess, a low rate lets none out and can't recover.
