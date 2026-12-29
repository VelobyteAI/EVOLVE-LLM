# More guesses for whoever guesses well

`adaptive_count max_guesses max_batch` goes by a question's own hit rate: all of `max_guesses` from 75%, half (at least two) from 50% and at the start, two from 25%, below that none for the rest of the reply; `probing_count` tries again. Nobody guesses while over `max_batch` questions run or wait, so a queue stops it; in `rests_in_order` those without a place don't count. Over 16 tokens to compute, none.
