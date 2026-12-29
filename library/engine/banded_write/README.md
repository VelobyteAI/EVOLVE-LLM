# Computed texts only up to a length

`banded_write min_len max_through min_gain ratio_denom` saves computed texts only between `min_len` and `max_through` tokens; longer ones wait until they leave their sequence. Both times the store must lack `min_gain` tokens and one part in `ratio_denom`. So long texts aren't written again and again, but the store has them late. `ratio_tiered_write` saves long texts early instead.
