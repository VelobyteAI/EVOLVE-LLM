# The other continuation, with a test for short matches

`sure_alt_match min_long max_order stretch short_cap window` is `lz_alt_match` with the rule of `sure_lz`: matches shorter than `min_long` count only if all equally long ones go on with the same token, and then give at most `short_cap` tokens. The first match must pass too, though its token is never guessed. It says nothing where the own text has gone on in only one way, and searches the `window` twice.
