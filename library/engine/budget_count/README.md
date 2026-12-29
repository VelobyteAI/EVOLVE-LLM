# An equal share for each, less for bad guessers

`budget_count token_budget max_draft min_accept probe_every` allows `token_budget` divided by the questions in the list, less one, at most `max_draft`. A question gets all that until it has tried 4 tokens, and from 60% right or twice `min_accept`; from `min_accept` half; below it up to 4 at every `probe_every`th count. `min_accept` 0 always gives all. With more than one token to compute it gets none.
