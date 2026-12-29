# The other continuation, running on

`lz_alt_match min_order max_order stretch window` is `self_alt_match` whose copy may run on into its own guess at the end of the text. It never guesses the token that the longest match names, but follows the longest match that goes on differently, and says nothing if there is none. Both matches need `min_order` tokens, and each that agreed allows `stretch` guessed ones; it searches the `window` twice.

## Its numbers

`lz_alt_match.max_order` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. It also bounds a guess, to `max_order` times `stretch` tokens. A higher value tells long matches apart and allows longer guesses.
