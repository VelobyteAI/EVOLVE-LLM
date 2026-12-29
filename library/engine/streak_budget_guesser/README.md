# Guesses that pay, within a budget

`streak_budget budget gain trial often tries guesser` is `second_chance` with at most `budget` guessed tokens in a call, also while all may try. It looks at no streak: `tries` is how many calls in a row a new try lasts. The budget goes by the list's order, not by who guesses well, and a guess that doesn't fit is dropped whole; a higher `gain` holds back more, a higher `often` makes new tries rarer.

## Its numbers

`streak_budget.trial` is how many guessed tokens of a question are checked before `gain` is asked of it. Until then its guesses go out whenever they fit `budget`. A higher value gives new questions a longer start.
