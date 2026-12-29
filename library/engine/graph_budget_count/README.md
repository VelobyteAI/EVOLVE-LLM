# Guesses that fill a call up to a size

`graph_budget_count graph_cap max_draft floor_draft min_rate` hands out what all tokens to compute in the list, whole prompts too, leave of `graph_cap`: up to `max_draft` for each reply in list order, so the last may get none. If nothing is left, each gets `floor_draft`. One below `min_rate`% right after 4 tried tokens gets none, and its rate can't recover; 0 turns that off. The average hit rate doesn't matter.
