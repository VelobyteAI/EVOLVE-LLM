# Copy from any text, own text preferred

`biased_corpus` copies what followed the longest match in the question's own text, the other questions' or up to `max_docs` kept ones, at most match length times `stretch` tokens. Another text must match over `self_bias` tokens longer than an own match of `min_order`. A larger `window` finds more and searches longer; finished texts are kept only while `max_docs` exceeds the questions in the list.

## Its numbers

`biased_corpus.max_order` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. It also bounds a guess, to `max_order` times `stretch` tokens. A higher value tells long matches apart and allows longer guesses.
