# Copy from any text, own text preferred

`biased_corpus` copies what followed the longest match in the question's own text, the other questions' or up to `max_docs` kept ones, at most match length times `stretch` tokens. Another text must match over `self_bias` tokens longer than an own match of `min_order`. A larger `window` finds more and searches longer; finished texts are kept only while `max_docs` exceeds the questions in the list.
