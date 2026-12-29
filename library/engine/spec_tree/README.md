# Two guesses for one question

`spec_tree` takes an `adviser`, two guessers, `primary` and `alternate`, and a `count`; if both guess and differ, the question gets a second sequence, one call checks both, and the guess with more right tokens wins. If `primary` has none, `alternate` isn't used. It helps when the two err in different places, and costs a sequence, perhaps with a stored text, and more tokens to check.
