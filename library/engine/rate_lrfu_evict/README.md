# A sum of rate, time, wanted and length

`rate_lrfu_evict rate recent want len grace` adds uses per age times `rate`, `recent` over the time unused, `want` per token a waiting question shares, and `len` per token; the lowest sum goes. Raising a number gives its part more weight. The length never fades, so a large `len` keeps long texts nobody uses; it is only halved for texts used at most once, unwanted and unused for `grace`.
