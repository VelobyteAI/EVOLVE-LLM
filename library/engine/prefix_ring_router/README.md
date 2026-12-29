# The same beginning to the same port

`prefix_ring_router prefix_len dir_cap imbalance_cap max_util_pct owed_weight` sends prompts with the same first `prefix_len` tokens to the port that had them last. It remembers `dir_cap` beginnings; a new one goes to a port computed from its tokens. It takes the one with least work if that port ever failed, has over `max_util_pct` percent of its sequences asked for, or over `imbalance_cap` tokens more work.
