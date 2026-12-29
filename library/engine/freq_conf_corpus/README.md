# Strong matches in full, short ones by vote

`freq_conf_corpus` joins `conf_biased_corpus` and `freq_biased_corpus`: a match of `strong_len` tokens fills the allowance, recent own matches get `near_bonus`, and own matches under `min_order` still give up to `short_cap` tokens if `agree_pct` percent of them go on alike. It guesses on weak evidence too, since a single match counts as agreed. With `min_order` 1 the vote never happens.
