# By hit rate, with a try for those who stopped

`probing_count max_guesses max_batch probe_every` is `adaptive_count`, but a question starts with all of `max_guesses` until it has tried 4 tokens, and one below 25% right gets one guess at every `probe_every`th count, so its rate can recover. A higher `probe_every` tries less often. Nobody guesses with over `max_batch` questions in the list, nor does a question with over 16 tokens to compute.
