# One call at a time, with guesses

`places` is the number of sequences that the first callable offers, at most 65,536. It decides nothing: it is the number to give to an adviser that asks how many sequences there are, in engines such as `guessing` that use only the first callable.

`guessing ground adviser guesser count` runs one call at a time on the first callable. The adviser says before every call who goes and where, so a new request can take a running reply's sequence; `count` says how many tokens each may guess, `guesser` which. If an answer isn't ready, the request goes again without a guess. Prompts are never cut, so a long one holds up all; `cut_guessing` cuts them.
