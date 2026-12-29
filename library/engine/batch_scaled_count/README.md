# A fixed number of guesses, divided by the questions

`batch_scaled_count max_guesses fresh_cut` divides `max_guesses` evenly by the number of questions that run or wait, and doesn't look at how good the guesses are. With more questions than `max_guesses` nobody guesses, nor does a question with more than `fresh_cut` tokens to compute. In `running_ahead` it does the same as `shared_count` with `guesses` and `budget` both at `max_guesses`.
