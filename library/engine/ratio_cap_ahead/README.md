# One share for small calls, another for large ones

`ratio_cap_ahead max_split share high_share min_ahead` starts the next call if at least `min_ahead` entries go on and they are `share`% of those that are out, or `high_share`% when more than `max_split` are out. It doesn't look at who waits. A `high_share` above `share` keeps large calls together, at the price of a pause for replies that could go on; with both equal and `min_ahead` at 0 it is `enough_ahead`.
