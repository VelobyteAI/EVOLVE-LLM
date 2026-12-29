# A budget that follows how many guesses are right

`streak_gain min_b max_b alpha hi mid mn tr g` is `priority_budget` with three groups and a budget that follows the average percentage right, not streaks. A higher `alpha` is slower. Those between `mn` and `mid` guess only while it is 35 or more, those under `mn` not at all; for `tr` tokens all count as `mid`. With `min_b` shorter than a guess, a low average can't recover.
