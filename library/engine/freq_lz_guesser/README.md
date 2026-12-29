# Copy from the own text, short matches by vote

`freq_lz_guesser` copies what followed the longest match in the question's own text only, match length times `stretch` tokens. A match under `min_long`, where `conf_lz_guesser` would be silent, still gives up to `short_cap` tokens if `agree_pct` percent of the equally long matches go on with the same token; a single match always passes. Raising `min_long` leaves more matches to the vote.
