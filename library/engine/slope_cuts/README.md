# Pieces by the time of a token

`slope_first target alpha min_budget max_budget reserve` works out from each call how many tokens would have taken `target` ms and moves there: at once down, slowly up, slower with a higher `alpha`. All else the last call carried comes off, and free tokens less `reserve` are a limit, but it never gives less than `min_budget`. Without reports of times, as in `rests_in_order`, it stays at twice `min_budget`.

`slope_rest target alpha min_budget max_budget reserve` learns a budget as `slope_first` does and shares it as `shared_budget` does. It starts at four times `min_budget` and stays there without reports of times, which only `hearing_cuts` gives. With little free memory, or after a call with many tokens it didn't plan, prompts may get nothing, whatever `min_budget` says. `rests_in_order` has no place for it.
