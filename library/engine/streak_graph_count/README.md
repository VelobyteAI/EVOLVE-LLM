# Two lengths of guess within one budget

`streak_graph_count graph_cap base_draft high_draft high_pct low_pct` gives `high_draft` from `high_pct`% right, `base_draft` from `low_pct`% and until 4 tokens were tried, none below, and then the rate can't recover. In list order it hands out what all tokens to compute in the list, whole prompts too, leave of `graph_cap`; if nothing is left, nobody guesses. Streaks don't count.
