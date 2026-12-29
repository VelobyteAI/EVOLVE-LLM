# Copy from the own text, recent matches preferred

`conf_lz_guesser` copies what followed the longest match in the question's own text only and can go on repeating a loop. A match of `sl` tokens fills the whole allowance, a shorter one from `ml` on gives its length times `st`. Matches within `nw` tokens count `nb` longer; with `nb` 0 `nw` does nothing.

## Its numbers

`conf_lz_guesser.win` is how many tokens at the end of the question's own text are searched. A higher value finds more and makes each guess take longer.
