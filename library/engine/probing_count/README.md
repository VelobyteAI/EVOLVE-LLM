# By hit rate, with a try for those who stopped

`probing_count max_guesses max_batch probe_every` is like `adaptive_count`, but new questions start with all of `max_guesses`, and one below 25% right gets one guess at every `probe_every`th count. A higher `probe_every` tries less often; a reply going ahead loses such a try unless it is 1. Nobody guesses while over `max_batch` questions run or wait; in `rests_in_order` those without a place don't count.
