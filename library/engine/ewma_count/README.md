# The same number for all, by the average hit rate

`ewma_count max_guesses max_batch fresh_cut` allows every question `max_guesses` times one average hit rate, at least one token. The average starts at 75% and moves a quarter of the way to the rate of all questions in the list at each count. Below 12.5% nobody guesses, so it can hardly recover. Nor does anybody with over `max_batch` questions in the list, or a question with over `fresh_cut` tokens to compute.
