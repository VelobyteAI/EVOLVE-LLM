# The same beginning to the same port

`prefix_ring_router prefix_len dir_cap imbalance_cap max_util_pct owed_weight` sends prompts with the same first `prefix_len` tokens where they last went. It recalls `dir_cap` such beginnings; new ones get a computed port. If it ever failed, has over `max_util_pct`% of its sequences asked for or `imbalance_cap` more work than the least, the cheapest gets it. Work: waiting plus `owed_weight` times unwritten tokens.
