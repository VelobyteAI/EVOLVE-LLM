# The second opinion, own text preferred

`biased_alt_match` finds the token `biased_corpus` would guess first and copies from the best match that goes on with another one; without a first choice it is silent. Alone it bets against the better match, so it suits a second guess beside `biased_corpus` with the same numbers. Like `alt_match` it searches twice, but it prefers the question's own text by `self_bias` tokens and keeps texts by question.
