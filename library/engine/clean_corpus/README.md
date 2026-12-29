# Copy from any text, the longest match wins

`clean_corpus` copies what followed the longest match in the question's own text, the other questions' or up to `max_docs` kept ones; on a tie its own text wins, just as in `biased_corpus` with `self_bias` 0. Raising `min_order` gives fewer and surer guesses, `stretch` longer ones. Every guess searches all these texts, and finished ones are kept only while `max_docs` exceeds the questions in the list.

## Its numbers

`clean_corpus.max_order` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. It also bounds a guess, to `max_order` times `stretch` tokens. A higher value tells long matches apart and allows longer guesses.

`clean_corpus.window` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
