# Rank that grows with the square of waiting

`rank_cache_wait_order u ad ow fw rv` adds the square of the seconds waited, divided by `ad`, to a question's rank, names the highest, and among equals the least work: length plus `ow` times the tokens it may write. A lower `ad` comes closer to order of arrival. No rank counts as `u`. The last `rv` places are for raised ranks above `u` or work up to `fw`. Despite its name it looks at nothing stored.
