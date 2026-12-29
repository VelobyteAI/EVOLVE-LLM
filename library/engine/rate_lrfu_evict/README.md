# A sum of rate, time, wanted and length

`rate_lrfu_evict rw rs ww lw sg` adds uses per age times `rw`, `rs` over the time unused, `ww` per token a waiting question shares, and `lw` per token; the lowest sum goes. Raising a number gives its part more weight. The length never fades, so a large `lw` keeps long texts nobody uses; it is only halved for texts used at most once, unwanted and unused for `sg`.
