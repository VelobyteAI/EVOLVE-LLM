# Beginnings that aren't overwritten

`slot_pinned pin_len coalesce_share` is `prefix_lru pin_len` with two reasons to wait: a question would overwrite the only copy of a beginning of `pin_len` tokens, or has fewer than `coalesce_share` stored while one in the call begins with the same. The first in line is exempt, and all behind one that waits wait too, unlike in `prefix_grouped`. With both numbers at their highest it is `prefix_lru`.
