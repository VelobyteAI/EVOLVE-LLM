# The other continuation

`self_alt_match min_order max_order stretch window` finds the match `self_suffix` would use, leaves out every place that goes on with the same token, and copies from the longest match left. So it guesses only where the own text has gone on in two ways, and never what the longest match says. Both matches need `min_order` tokens; it searches twice; the copy stops at the end of the text; `lz_alt_match` runs on.

## Its numbers

`self_alt_match.max_order` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. It also bounds a guess, to `max_order` times `stretch` tokens. A higher value tells long matches apart and allows longer guesses.

`self_alt_match.stretch` is how many tokens at most a match guesses for each that agreed. A higher value guesses longer, and wrongly more often.

`self_alt_match.window` is how many tokens at the end of the question's own text are searched. A higher value finds more and makes each guess take longer.
