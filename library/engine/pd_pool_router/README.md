# Fewest tokens to go

`pd_pool_router short_prefill decode_protect rem_pct owed_weight` is close to `cost_aware_router`, but doesn't divide the load by the number of sequences, so it suits ports of equal size. Prompts above `short_prefill` avoid ports with long replies to write, as `decode_protect` says. It forms no pools. `rem_pct` counts a share of all texts kept there as stored. One failure ever puts a port last.
