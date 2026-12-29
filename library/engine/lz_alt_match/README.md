# The other continuation, running on

`lz_alt_match min_order max_order stretch window` is `self_alt_match` whose copy may run on into its own guess at the end of the text. It never guesses the token that the longest match names, but follows the longest match that goes on differently, and says nothing if there is none. Both matches need `min_order` tokens, and each that agreed allows `stretch` guessed ones; it searches the `window` twice.
