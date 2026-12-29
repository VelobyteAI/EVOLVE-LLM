# Copies that run on into themselves

`lz_suffix min_order max_order stretch window` is `self_suffix` whose copy goes on into its own guess at the end of the text, so a short loop is guessed over and over. It guesses at most `stretch` tokens for each that agreed; a higher `min_order` means fewer, safer guesses, a higher `max_order` longer matches, a higher `window` a longer search. With `min_order` above `max_order` it never guesses.
