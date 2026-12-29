# Copies on from the longest match

`prompt_lookup min_ngram max_ngram window` finds the longest, then newest, agreement with the end of the question's own text and copies what followed, up to the count allowed or the end of the text. A higher `min_ngram` gives fewer and safer guesses, `max_ngram` ends the search, `window` is how far back it looks. It searches once; unlike `lz_suffix` it can't run on past the end, so a short loop gives a short guess.
