# Three bands by waiting

`band_wait_order u sl asc ow fw rv` puts who has waited `sl` seconds first, then ranks above `u` and who has waited half of `sl`, then the rest. In a band short work goes first, unless waiting makes up for it: a higher `asc` counts seconds for more. Work is length plus `ow` times the tokens it may write. The last `rv` places are closed to the third band, unless the work is at most `fw`.
