# The same number of guesses, always

`fixed_count guesses fresh` allows every question `guesses` tokens, whatever came of earlier ones and however many questions run. One with more than `fresh` tokens to compute gets none: 1 means only running replies, a higher number lets prompts that are nearly read guess too, and 0 lets nobody. It never stops bad guesses, so take it with a guesser that is careful itself.
