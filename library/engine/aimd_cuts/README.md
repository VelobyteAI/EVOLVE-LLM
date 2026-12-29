# Pieces that grow in steps and fall by a share

`aimd_first target step_up drop_pct min_budget` learns the first request's piece. A call within `target` ms that used half the budget adds `step_up`; a slower one cuts to `drop_pct`%, or to what it carried if less, so a slow small call drops it to `min_budget`. What else the last call carried is taken off. It starts at twice `min_budget`; only `hearing_cuts` reports times, in `rests_in_order` it stays there.

`aimd_rest target step_up drop_pct min_budget` learns a budget as `aimd_first` does, but shares it among the whole call as `shared_budget` does: replies and the first request come off first, then prompts in order. It starts at four times `min_budget`, but learns from twice that number, so the first timed call mostly lowers it. Tokens it didn't plan, such as guesses, come off the next call and may leave prompts none.
