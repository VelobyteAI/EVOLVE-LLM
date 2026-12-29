# The own text has an advantage

`sure_biased_corpus mo mx st sb sc md win` lets another question's text win only if it agrees on over `sb` tokens more than an own match of `mo` up. Shorter own ones guess up to `sc` if all agree, but a longer one elsewhere below `mo` silences them. It holds `md` texts; with no more than the questions at once, no ended one stays.

## Its numbers

`sure_biased_corpus.mx` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. It also bounds a guess, to `mx` times `st` tokens. A higher value tells long matches apart and allows longer guesses. A place that reaches it counts as sure, whatever other places go on with.

`sure_biased_corpus.st` is how many tokens at most a match guesses for each that agreed. A higher value guesses longer, and wrongly more often.

`sure_biased_corpus.win` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
