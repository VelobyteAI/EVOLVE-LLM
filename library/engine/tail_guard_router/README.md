# Short replies away from long ones

`tail_guard_router short_out straggler_depth straggler_pen queue_weight store_cost fail_weight` keeps questions that may write at most `short_out` tokens off ports whose running replies have on average over `straggler_depth` left; `straggler_pen` says how strongly. `queue_weight` weighs the load, twice for a rank above 1000. Below 4, `store_cost` favours ports that keep much text of any kind.
