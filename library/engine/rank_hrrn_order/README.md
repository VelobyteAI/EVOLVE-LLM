# Rank that grows, then waiting against length

`rank_hrrn_order usual age_cap wait_boost out_weight reserved` raises a rank by one for every `age_cap` seconds, names the highest, and among equals the most waiting for its work: 1 plus `wait_boost` a second, divided by length plus `out_weight` times the tokens it may write. A lower `wait_boost` favours short ones more. No rank counts as `usual`; the last `reserved` places need a raised one above it.
