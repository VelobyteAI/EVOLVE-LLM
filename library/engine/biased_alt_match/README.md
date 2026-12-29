# The second opinion, own text preferred

`biased_alt_match` finds the token `biased_corpus` would guess first and copies from the best match that goes on with another one; without a first choice it is silent. Alone it bets against the better match, so it suits a second guess beside `biased_corpus` with the same numbers. Like `alt_match` it searches twice, but it prefers the question's own text by `self_bias` tokens and keeps texts by question.

## Its numbers

`biased_alt_match.min_order` is how many tokens at the end of the question's text have to agree with a place before the tokens behind that place are guessed. A lower value guesses more often, and is wrong more often. It holds for both matches, the one left out and the one taken.

`biased_alt_match.max_order` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. It also bounds a guess, to `max_order` times `stretch` tokens. A higher value tells long matches apart and allows longer guesses.

`biased_alt_match.stretch` is how many tokens at most a match guesses for each that agreed. A higher value guesses longer, and wrongly more often.

`biased_alt_match.max_docs` is how many texts are kept, the one longest without a guess given up first. The open questions are among them, so ended ones stay only while `max_docs` exceeds the open questions. A higher value finds more and makes each guess take longer.

`biased_alt_match.window` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
