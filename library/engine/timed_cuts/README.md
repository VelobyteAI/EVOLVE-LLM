# Pieces that find the size for a time

`timed_first target start` looks for the most tokens with which a call stays within `target` ms: it tries between the largest quick size and the smallest slow one, and higher after 64 quick calls. The first request's piece is that less all else the last call carried, at least 16. A higher `target` holds up replies more. Without reports, which only `hearing_cuts` gives, it stays at `start`, as in `rests_in_order`.

`timed_rest target start` looks for a budget as `timed_first` does, but for the whole call, and shares it as `shared_budget` does, prompts last and in order. What the last call carried beyond its plan, such as guesses, comes off the next, so prompts may get nothing. It starts at twice `start` and stays there without reports, which only `hearing_cuts` gives. `rests_in_order` has no place for it.
