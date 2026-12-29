# Short matches only if they all agree

`sure_lz min_long max_order stretch short_cap window` is `lz_suffix` from `min_long` agreeing tokens on. A shorter match, even of one token, still guesses up to `short_cap` tokens if all equally long matches in the `window` go on with the same token. Raising `min_long` sends more matches through that test, raising `short_cap` risks more on them; a larger `window` finds more places, and more that disagree.
