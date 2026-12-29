# Limits on a call that let others pass

`coalesce_skip token_budget min_share` is `coalesced` without its draw limit, and a question that doesn't fit is passed over instead of stopping all behind it. Raising `token_budget` lets a call read more. A question waits if it shares `min_share` tokens with one in the call and they aren't stored yet; the largest value turns that off. A long prompt may be passed until it is first. It takes no other parts.
