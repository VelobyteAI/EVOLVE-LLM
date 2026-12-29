# The same number for all, by the average hit rate

`ewma_count max_guesses max_batch fresh_cut` gives every question `max_guesses` times one average hit rate, which starts at 75%. Below 12.5% all stop, and once the questions that have guessed are gone, for good. Nobody guesses while over `max_batch` questions run or wait, so a queue stops it; in `rests_in_order` those without a place don't count. One with more than `fresh_cut` tokens to compute gets none.
