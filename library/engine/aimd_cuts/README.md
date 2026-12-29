# Pieces that grow in steps and fall by a share

`aimd_first target step_up drop_pct min_budget` sizes the first request's piece by the times that are reported; without any it stays at twice `min_budget`. A call within `target` ms that used half the budget adds `step_up`; a slower one cuts the budget to `drop_pct`%, or to what it carried if less, but not below `min_budget`. What else the last call carried is taken off, so the piece is smaller beside other work.

`aimd_rest target step_up drop_pct min_budget` learns a budget as `aimd_first` does, but shares it as `shared_budget` does: replies and the first request come off first, then prompts in order. Untimed it is four times `min_budget`, but learning starts from twice `min_budget`, so the first timed call mostly lowers it. Tokens it didn't plan, such as guesses, come off the next call and may leave prompts none.
