# A fixed number of guesses, divided by the questions

`batch_scaled_count max_guesses fresh_cut` allows each question `max_guesses` divided by the number of questions in the list, rounded down, and at most one less than it may still write. Hit rates don't matter. With more questions than `max_guesses` nobody guesses, nor does one with more than `fresh_cut` tokens to compute. `shared_count` divides in the same way and has a cap for each question besides.
