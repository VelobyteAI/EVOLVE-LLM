# The other continuation, with a test for short matches

`sure_alt_match min_long max_order stretch short_cap window` is `lz_alt_match` with the rule of `sure_lz`: matches shorter than `min_long` count only if all equally long ones go on with the same token, and then give at most `short_cap` tokens. The first match must pass too, though its token is never guessed. It says nothing where the own text has gone on in only one way, and searches the `window` twice.

## Its numbers

`sure_alt_match.max_order` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. It also bounds a guess, to `max_order` times `stretch` tokens. A higher value tells long matches apart and allows longer guesses. A place that reaches it counts as sure, whatever other places go on with.

`sure_alt_match.stretch` is how many tokens at most a match of `min_long` or more guesses for each that agreed; shorter ones go by `short_cap`. A higher value guesses longer, and wrongly more often.
