# A budget divided evenly

`shared_count guesses budget fresh` allows each question `guesses`, but at most `budget` divided by the number of questions that run or wait; in `rests_in_order` those without a place don't count. So a queue shrinks the shares, and with more questions than `budget` nobody guesses. What one doesn't use is lost. Hit rates don't matter. Over `fresh` tokens to compute it gives none, with `fresh` 0 never any.
