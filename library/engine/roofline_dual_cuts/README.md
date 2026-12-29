# Pieces by time, with two targets

`roofline_dual_first dm pm bs st al` is `roofline_timed_first` with two targets and a budget for each: `dm` ms for calls that carried anything besides this piece, `pm` ms for those with it alone. A lower `dm` spares replies, a higher `pm` reads lone prompts faster. The next piece goes by the last call's kind; a change restarts the search. Only `hearing_cuts` reports times; in `rests_in_order` it stays at `st`.

`roofline_dual_rest dm pm bs st al` is `roofline_timed_rest` with two targets, but not as the names suggest: `dm` ms holds only for calls with tokens beyond its plan, such as guesses, and `pm` ms for all others, also those with replies. So a high `pm` holds up replies, and without guesses `dm` hardly matters. A change of kind restarts the search. Only `hearing_cuts` reports times; else it stays at twice `st`.
