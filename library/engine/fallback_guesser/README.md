# A second guesser for when the first is short

`fallback_guesser` takes the guess of `primary` if it has at least `min_primary` tokens, otherwise that of `secondary`, even if that one is empty or shorter. With `min_primary` 1 the second only fills silences; a higher one hands over more often, and always where fewer tokens are allowed than `min_primary`. Both guessers are asked for every question at every call, so both searches are paid for.
