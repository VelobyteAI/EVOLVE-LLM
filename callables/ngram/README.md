# A drafter without a model

[ngram.c](ngram.c) looks for the most recent earlier place where the last few tokens of the history also occur, and answers with the token that followed. A longer match wins over a more recent one. Without any match it repeats the last token. It looks back at most 4096 tokens, which bounds the time per answer.

The configuration is the longest match in decimal, 1 to 99. An empty configuration means 3. It can draw up to the longest sequence, so the worker can ask for a whole run of guesses in one entry.
