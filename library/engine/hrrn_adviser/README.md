# Waiting against work

`hrrn_adviser base_budget cache_weight dup_share` prefers long waits for few tokens to compute, and adds `cache_weight`, 16 at most, for each stored token, which easily outweighs waiting. `base_budget` bounds a call's tokens, only half of it with over two questions; one above goes only as the oldest. With under `dup_share` stored it waits for one that begins alike. In `rests_in_order` replies go on anyway.
