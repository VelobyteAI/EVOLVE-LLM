# Save when a large share is new

`gain_ratio_write min_len denom` saves a text of at least `min_len` tokens if the store lacks at least one part in `denom` of it, by the same rule when it is computed and when it leaves. Raising `denom` saves smaller additions; with 1 only texts of which nothing is stored. The longer a text, the more must be new, so a small addition to a long one isn't saved. `ratio_tiered_write` has a share for each moment.
