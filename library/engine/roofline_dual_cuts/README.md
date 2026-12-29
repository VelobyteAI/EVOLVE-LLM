# Pieces by time, with two targets

`roofline_dual_first dm pm bs st al` is `roofline_timed_first` with two targets and a budget for each: `dm` ms for calls that carried anything besides this piece, `pm` ms for those with it alone. A lower `dm` cuts smaller beside replies, a higher `pm` reads lone prompts in larger pieces. The next piece goes by the last call's kind; a change restarts the search. Without reported times it stays at `st`.

`roofline_dual_rest dm pm bs st al` is `roofline_timed_rest` with two targets, but not as the names suggest: `dm` ms holds only for calls with tokens beyond its plan, such as guesses, and `pm` ms for all others, also those with replies. So a high `pm` holds up replies, and without guesses `dm` hardly matters. A change of kind restarts the search. Without reported times it stays at twice `st`.

## Its numbers

`roofline_dual_first.bs` is the time in ms of each call that counts as fixed, whatever its tokens. It is taken off the measured time and off the target. The closer it is to the target, the more a quick or slow call moves the budget.

`roofline_dual_first.al` rounds the piece down to a multiple of this many tokens; a piece smaller than `al` stays as it is, and 16 is the least. 1 rounds nothing.

`roofline_dual_rest.bs` is the time in ms of each call that counts as fixed, whatever its tokens. It is taken off the measured time and off the target. The closer it is to the target, the more a quick or slow call moves the budget.

`roofline_dual_rest.al` rounds the shared budget, not each piece, down to a multiple of this many tokens; a budget smaller than `al` stays as it is. 1 rounds nothing.
