# Copy from where the most text follows

`cont_first_corpus` is `deep_order_corpus` with another ranking: among other texts' matches of `trust_order` tokens or more, the one with more text behind it wins, up to `min_cont` tokens, and only then the longer match. That allows long guesses, at the price of passing over closer matches. An own match counts as having full room, and `stretch` works only if `min_order` is below `trust_order`.
