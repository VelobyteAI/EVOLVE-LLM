# The own text first, then the others

`priority_corpus min_ngram max_ngram cap` has the sources of `ring_corpus` but takes them in order: the own text, then the sequences, then the store of recent endings. The first with `min_ngram` agreeing tokens is used, even if a later one agrees longer, so a higher `min_ngram` sends more questions to the texts of others. `cap` is the size of the store and the search window, and many sequences soon fill it.

## Its numbers

`priority_corpus.max_ngram` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. A higher value tells long matches apart and searches longer. The length of a guess doesn't depend on it.
