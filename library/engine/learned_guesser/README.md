# Guesses that the callable tells

`learned_guesser lines` guesses nothing by itself: it repeats what the callable told for a request, if that was told for exactly the present length of its text, and else stays silent. `lines` is how many told guesses it keeps for all requests together, newest first. With fewer than the requests that run at once, some lose theirs. It needs an engine that passes on what the callable tells.
