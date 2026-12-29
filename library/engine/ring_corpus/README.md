# The longest match in any sequence

`ring_corpus min_ngram max_ngram cap` copies from the longest match in the own text, all sequences and a store of `cap` tokens; the own text wins ties. At every call the store takes the last 64 tokens of every sequence again, so it fills with repeats and reaches few calls back unless `cap` is large. `cap` is also the search window, a higher `min_ngram` guesses less, and guesses can show what others wrote.

## Its numbers

`ring_corpus.max_ngram` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. A higher value tells long matches apart and searches longer. The length of a guess doesn't depend on it.
