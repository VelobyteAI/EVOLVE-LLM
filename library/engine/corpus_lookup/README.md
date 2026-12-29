# Copy from any running text

`corpus_lookup` finds the longest match for the end of the question, up to `max_ngram` tokens, in the last `window` tokens of its own text and of each sequence, and copies all that is allowed. Matches under `min_ngram` give nothing; raising it gives fewer, surer guesses. It keeps no older texts, and a copy stops at the end of the text, so a loop of one token gives a guess of one token, where `clean_corpus` goes on.
