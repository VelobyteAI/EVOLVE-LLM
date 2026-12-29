# Short matches only if they all agree

`sure_lz min_long max_order stretch short_cap window` is `lz_suffix` from `min_long` agreeing tokens on. A shorter match, even of one token, still guesses up to `short_cap` tokens if all equally long matches in the `window` go on with the same token. Raising `min_long` sends more matches through that test, raising `short_cap` risks more on them; a larger `window` finds more places, and more that disagree.

## Its numbers

`sure_lz.max_order` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. It also bounds a guess, to `max_order` times `stretch` tokens. A higher value tells long matches apart and allows longer guesses. A place that reaches it counts as sure, whatever other places go on with.

`sure_lz.stretch` is how many tokens at most a match of `min_long` or more guesses for each that agreed; shorter ones go by `short_cap`. A higher value guesses longer, and wrongly more often.
