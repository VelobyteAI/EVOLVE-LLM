# A budget that follows the hit rate

`ewma_budget` is `budget_whole` with a budget that starts halfway and moves from `min_b` to `max_b` with the average hit rate of all questions in the list, over their whole history. A higher `alpha` reacts more slowly, and at 90 it rises only if the rate is 10 points higher. With `min_b` shorter than a guess, a low rate lets none out and can't recover. `min_rate` and `trial` shut out questions with a poor record.
