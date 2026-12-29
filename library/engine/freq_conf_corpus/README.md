# Strong matches in full, short ones by vote

`freq_conf_corpus` joins `conf_biased_corpus` and `freq_biased_corpus`: a match of `strong_len` tokens fills the allowance, one from `min_order` on gives its length times `stretch`, and own ones within `near_win` count `near_bonus` longer. Own matches under `min_order` still give up to `short_cap` tokens if `agree_pct` percent of them go on alike; a single one always does. With `min_order` 1 the vote never happens.
