# Pieces by the time of a token

`slope_first target alpha min_budget max_budget reserve` works out from each call how many tokens would have taken `target` ms, up to `max_budget`, and moves there: down at once if the call was slower, else slowly, slower with a higher `alpha`. All else the last call carried comes off, and free tokens less `reserve` are a limit, but the least is `min_budget`. Without reported times it stays at twice `min_budget`.

`slope_rest target alpha min_budget max_budget reserve` learns a budget as `slope_first` does and shares it as `shared_budget` does. It goes by the times that are reported; without any it stays at four times `min_budget`. Free tokens less `reserve` are a limit. If they are few, or after a call with many tokens it didn't plan, prompts may get nothing, whatever `min_budget` says.
