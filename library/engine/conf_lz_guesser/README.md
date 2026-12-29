# Copy from the own text, recent matches preferred

`conf_lz_guesser` copies what followed the longest match in the question's own text only and can go on repeating a loop. A match of `strong_len` tokens fills the whole allowance, a shorter one from `min_len` on gives its length times `stretch`. Matches within `near_win` tokens count `near_bonus` longer; with `near_bonus` 0 `near_win` does nothing.
