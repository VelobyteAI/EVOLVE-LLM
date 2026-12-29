# Copy from any text, short matches by vote

`freq_biased_corpus` is `biased_corpus` with a last resort: if the own match is shorter than `min_order`, it still guesses up to `short_cap` tokens when `agree_pct` percent of the equally long own matches go on with the same token. A single match always agrees with itself, and a longer match elsewhere that is still under `min_order` silences the vote. Raising `short_cap` risks more wrong tokens.
