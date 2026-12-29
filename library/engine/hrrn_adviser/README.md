# Waiting against work

`hrrn_adviser base_budget cache_weight dup_share` takes the first in line, then prefers long waits for few tokens to compute, and adds `cache_weight`, 16 at most, for each stored token, which easily outweighs waiting. `base_budget` bounds a call's tokens, only half of it with over two questions; one above goes only as the first in line. With under `dup_share` stored, one sits out beside one that begins alike.
