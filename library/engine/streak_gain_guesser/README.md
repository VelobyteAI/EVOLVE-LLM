# A budget that follows how many guesses are right

`streak_gain min_budget max_budget alpha high mid min trial guesser` is `priority_budget` with three groups and a budget that follows the average percentage right, not streaks. A higher `alpha` is slower. Those between `min` and `mid` guess only while it is 35 or more, those under `min` not at all; for `trial` tokens all count as `mid`. With `min_budget` shorter than a guess, a low average can't recover.
