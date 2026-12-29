# Copy from the own text, short matches by vote

`freq_lz_guesser` copies what followed the longest match in the question's own text only, match length times `stretch` tokens. A match under `min_long`, where `conf_lz_guesser` would be silent, still gives up to `short_cap` tokens if `agree_pct` percent of the equally long matches go on with the same token; a single match always passes. Raising `min_long` leaves more matches to the vote.

## Its numbers

`freq_lz_guesser.max_order` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. It also bounds a guess, to `max_order` times `stretch` tokens. A higher value tells long matches apart and allows longer guesses. The vote then counts only the places seen so far.

`freq_lz_guesser.window` is how many tokens at the end of the question's own text are searched. A higher value finds more and makes each guess take longer.
