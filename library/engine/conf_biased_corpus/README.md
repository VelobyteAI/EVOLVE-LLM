# Copy from any text, all of it after a strong match

`conf_biased_corpus` is `biased_corpus`, but a match of `strong_len` tokens ends the search and fills the whole allowance; shorter ones from `min_order` on give their length times `stretch`. In the question's own text a match within the last `near_win` tokens counts `near_bonus` tokens longer, so recent text wins. A low `strong_len` searches less and guesses more, but trusts chance matches.
