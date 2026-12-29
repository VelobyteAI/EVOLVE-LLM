# `coalesce_skip` with less comparing

`prefix_resume token_budget min_share` makes the same calls as `coalesce_skip` with the same numbers, and only remembers how far a waiting text agreed with a stored one, to compare less. `token_budget` bounds the tokens a call computes, and whoever doesn't fit is skipped, except the first. With fewer than `min_share` stored, a question sits out if one in the call begins with the same `min_share`; 0 turns that off.
