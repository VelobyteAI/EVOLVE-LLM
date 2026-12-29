# A fixed budget, shared by hit rate

`gain_trimmed` cuts the guesses of a call to shares of `b` tokens in proportion to each question's hit rate, at least one token each while the budget lasts. Until a question has tried `tr` tokens it counts as `pw` percent, so a higher `pw` favours new ones; under `mr` percent it gets nothing. What a short guess leaves goes to nobody, so the budget is often not used up.
