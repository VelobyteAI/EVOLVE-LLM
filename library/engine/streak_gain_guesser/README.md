# A budget that follows how many guesses are right

`streak_gain min_b max_b alpha hi mid mn tr g` is `priority_budget` with three groups and a budget that follows the average percentage right, not streaks. A higher `alpha` is slower. Those between `mn` and `mid` guess only while it is 35 or more, those under `mn` not at all; for `tr` tokens all count as `mid`. With `min_b` shorter than a guess, a low average can't recover.

## Its numbers

`streak_gain.max_b` is how many guessed tokens a call may have when all guesses were right. With a lower average the budget falls toward `min_b`. A higher value allows longer calls when guessing goes well. If it isn't above `min_b`, that always holds.

`streak_gain.hi` is the percentage of right guesses from which a question's guesses are the first to get the budget; those from `mid` on come next. A higher value puts fewer first.
