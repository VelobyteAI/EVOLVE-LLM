# Among equal matches, the one with more to copy

`slot_deep_corpus mo sl st mc sb nw nb md win` is `slot_conf_corpus` that chooses, among equally long matches in other texts, the one with more tokens after it, counted up to `mc`. That avoids matches at the very end of a text, with little to copy. `mc` is no minimum, own matches ignore it, and raising it means longer searches.
