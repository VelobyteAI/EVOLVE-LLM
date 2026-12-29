# The second opinion of a text search

`alt_match min_order max_order stretch cap` finds what followed the longest match, but copies from the longest one that goes on with another token, so it suits a second guess, not one alone. Both need `min_order` agreeing tokens, and each allows `stretch` guessed ones. It searches the own text, all sequences and a store of `cap`. Each call stores up to 256 tokens a sequence, so a small `cap` holds nothing older.

## Its numbers

`alt_match.max_order` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. It also bounds a guess, to `max_order` times `stretch` tokens. A higher value tells long matches apart and allows longer guesses.
