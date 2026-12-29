# Pieces that find the size for a time

`timed_first target start` looks for the most tokens with which a call stays within `target` ms: it tries between the largest quick size and the smallest slow one, and higher after 64 quick calls. The first request's piece is that less all else the last call carried, at least 16. A higher `target` allows larger pieces and longer calls. It goes by the times that are reported; without any it stays at `start`.

`timed_rest target start` looks for a budget as `timed_first` does, but for the whole call, and shares it as `shared_budget` does: replies and the first request come off first, then prompts in order. What the last call carried beyond its plan, such as guesses, comes off the next, so prompts may get nothing. It goes by the times that are reported; without any it stays at twice `start`.

## Its numbers

`timed_rest.target` is the time in ms that a call may take. The budget is looked for between what was quick enough and what was too slow. A higher value reads prompts in larger pieces, and replies pause longer.
