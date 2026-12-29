# Fewest tokens to go

`pd_pool_router sp dp rp ow` is close to `cost_aware_router`, but doesn't divide the load by the number of sequences, so it suits ports of equal size. Prompts above `sp` avoid ports with long replies to write, as `dp` says. It forms no pools. `rp` counts a share of all texts kept there as stored. One failure ever puts a port last.

## Its numbers

`pd_pool_router.ow` is how much each token weighs that a port's running replies still have to write, against 1 for each waiting and unread token. A higher value avoids ports whose replies have much left.
