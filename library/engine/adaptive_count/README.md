# More guesses for whoever guesses well

`adaptive_count max_guesses max_batch` goes by a question's own hit rate: all of `max_guesses` from 75%, half (at least two) from 50% and until four were tried, two from 25%, below that none, and then its rate can't recover; `probing_count` tries again. Nobody guesses while over `max_batch` questions are in the list, or with over 16 tokens to compute. Even a `max_guesses` below two gives two at the start.
