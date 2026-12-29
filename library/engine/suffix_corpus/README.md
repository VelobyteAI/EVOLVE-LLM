# The longest match anywhere, with a measured guess

`suffix_corpus min_order max_order stretch cap` is `ring_corpus` with two changes: a guess has at most `stretch` tokens for each that agreed, and the store takes the last 256 tokens of every sequence at each call, not 64. So the same `cap` reaches back over fewer calls; with many sequences it holds little that they don't hold themselves. A higher `min_order` guesses less, a higher `cap` searches and copies more.

## Its numbers

`suffix_corpus.max_order` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. It also bounds a guess, to `max_order` times `stretch` tokens. A higher value tells long matches apart and allows longer guesses.
