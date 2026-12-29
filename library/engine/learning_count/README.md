# As many guesses as came true so far

`learning_count guesses trial fresh` allows `guesses` until more than `trial` tokens of a question have been checked, and then that number times its own hit rate, plus one. It never goes to zero, so a question that guesses badly can recover, but keeps paying for one guess. A higher `trial` waits longer before it judges; a question with more than `fresh` tokens to compute gets none.
