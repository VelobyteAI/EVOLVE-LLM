# A moving budget, shared by hit rate

`gain_ewma` is `gain_trimmed` with a budget that starts halfway and moves from `min_b` to `max_b` with the average hit rate of all questions, slower with a higher `alpha`; at 90 it rises only if the rate is 10 points higher. Guesses are cut to shares by each question's own hit rate, `pw` percent until it has tried `tr` tokens, and none below `mr` percent. In `rests_in_order` replies still in a call use up shares.
