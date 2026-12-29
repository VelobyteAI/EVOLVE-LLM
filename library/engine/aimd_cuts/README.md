# Pieces that grow in steps and fall by a share

`aimd_first target step_up drop_pct min_budget` sizes the first request's piece by the times that are reported; without any it stays at twice `min_budget`. A call within `target` ms that used half the budget adds `step_up`; a slower one cuts the budget to `drop_pct`%, or to what it carried if less, but not below `min_budget`. What else the last call carried is taken off, so the piece is smaller beside other work.

`aimd_rest target step_up drop_pct min_budget` learns a budget as `aimd_first` does, but shares it as `shared_budget` does: replies and the first request come off first, then prompts in order. Untimed it is four times `min_budget`, but learning starts from twice `min_budget`, so the first timed call mostly lowers it. Tokens it didn't plan, such as guesses, come off the next call and may leave prompts none.

## Its numbers

`aimd_rest.target` is the time in ms that a call may take. After a slower one the budget falls, after a quicker one that used at least half of it the budget rises. A higher value reads prompts in larger pieces, and replies pause longer.

`aimd_rest.step_up` is by how many tokens the budget grows after a call within `target` ms that used at least half of it. A higher value finds a large budget sooner and more often goes too far.

`aimd_rest.drop_pct` is what stays of the budget, in percent, after a call over `target` ms, though never more than that call carried, nor less than `min_budget`. A lower value shortens the next calls more.
