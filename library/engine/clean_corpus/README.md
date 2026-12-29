# Copy from any text, the longest match wins

`clean_corpus` copies what followed the longest match in the question's own text, the other questions' or up to `max_docs` kept ones; on a tie its own text wins, just as in `biased_corpus` with `self_bias` 0. Raising `min_order` gives fewer and surer guesses, `stretch` longer ones. Every guess searches all these texts, and finished ones are kept only while `max_docs` exceeds the questions in the list.
