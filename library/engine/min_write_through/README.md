# Save what is computed, if it is worth it

`min_write_through min_len min_gain` is `write_through` with two bounds: a computed text is saved only if it has `min_len` tokens and the store lacks `min_gain` of them. A higher `min_gain` saves a growing text less often, in larger pieces. When a text leaves its sequence nothing is saved, so its end may be lost; `tiered_write` saves then too.
