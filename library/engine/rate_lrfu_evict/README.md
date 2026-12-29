# A sum of rate, time, wanted and length

`rate_lrfu_evict rate recent want len grace` adds uses per age times `rate`, `recent` over the time unused, `want` per token a waiting question shares, and `len` per token. The length never fades; it is only halved for texts used at most once, unwanted and unused for `grace`. In a store a use is a text found again. Elsewhere each call of a reply is one, so halving is rare; in `rests_in_order` the rate is mostly time.
