# Longer matches, longer guesses

`self_suffix min_order max_order stretch window` is `prompt_lookup` with a guess of at most `stretch` tokens for each token that agreed. A higher `min_order` guesses less often and more safely, a higher `max_order` allows longer matches and so longer guesses, and `window` is how far back it looks. The copy stops at the end of the text; `lz_suffix` runs on; with `min_order` above `max_order` it never guesses.
