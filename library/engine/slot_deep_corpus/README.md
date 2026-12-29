# Among equal matches, the one with more to copy

`slot_deep_corpus min_order strong_len stretch min_cont self_bias near_win near_bonus max_docs window` is `slot_conf_corpus` that chooses, among equally long matches in other texts, the one with more tokens after it, counted up to `min_cont`. That avoids matches at the very end of a text, with little to copy. `min_cont` is no minimum, own matches ignore it, and raising it means longer searches.
