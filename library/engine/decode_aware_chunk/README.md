# Smaller pieces with every reply

`decode_aware_chunk tokens short_cut` gives every prompt a piece of at most `tokens` divided by one more than the number of running replies, but at least 1. Requests with up to `short_cut` unread tokens count as replies and go whole, as does the first request. Unlike in `shared_budget`, each prompt gets the full piece, so many prompts make a large call. Raising `tokens` means fewer, longer calls.
