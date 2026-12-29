# Pieces by the time of a token

`slope_first target alpha min_budget max_budget reserve` works out from each call how many tokens would have taken `target` ms, up to `max_budget`, and moves there: down at once if the call was slower, else slowly, slower with a higher `alpha`. All else the last call carried comes off, and free tokens less `reserve` are a limit, but the least is `min_budget`. Without reported times it stays at twice `min_budget`.

`slope_rest target alpha min_budget max_budget reserve` learns a budget as `slope_first` does and shares it as `shared_budget` does. It goes by the times that are reported; without any it stays at four times `min_budget`. Free tokens less `reserve` are a limit. If they are few, or after a call with many tokens it didn't plan, prompts may get nothing, whatever `min_budget` says.

## Its numbers

`slope_rest.target` is the time in ms that a call may take. After each call the budget moves toward the tokens that would have taken this long. A higher value reads prompts in larger pieces, and replies pause longer.

`slope_rest.alpha` is how much of the old budget stays, in percent, after a call within `target` ms that used at least half of it. A higher value rises more slowly; at 100 it never rises. After a slower call the budget falls at once, whatever `alpha` is.

`slope_rest.max_budget` is the most tokens that the learned budget may reach. A lower value keeps calls short however quick they are. If it is below `min_budget`, that holds instead. The budget before the first reported time doesn't depend on it.
