# The same piece for every prompt

`fixed_chunk tokens` lets every request read at most `tokens` in a call, whatever else is in it. The limit is for each prompt and not for the call, so several prompts together can still make a large one; `shared_budget` limits the sum. Raising it reads a long prompt in fewer calls, but replies beside it wait longer for each token. As the feed of the first request it does cut, which `shared_budget` doesn't.
