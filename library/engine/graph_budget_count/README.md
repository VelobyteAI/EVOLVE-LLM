# Guesses that fill a call up to a size

`graph_budget_count graph_cap max_draft floor_draft min_rate` hands out what all tokens to compute leave of `graph_cap`, up to `max_draft` for each reply in list order, so the last may get none. Waiting prompts count whole, in `rests_in_order` only those that get a place; if they use up the cap, each reply gets `floor_draft`. One below `min_rate`% right never guesses again, and 0 turns that off.
