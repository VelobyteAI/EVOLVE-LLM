# An equal share for each, less for bad guessers

`budget_count token_budget max_draft min_accept probe_every` gives each reply `token_budget` over the number of questions, less one, at most `max_draft`. Waiting ones count, in `rests_in_order` only those that get a place. From 60% right, or twice `min_accept`, a reply gets all that, from `min_accept` half, below it up to 4 at every `probe_every`th count. A reply going ahead loses that try unless `probe_every` is 1.
