# Load per sequence, sparing long replies

`cost_aware_router spf dpr ow rp kw tw` is `ewma_tail_router` with one more cost: a new prompt above `spf` tokens avoids ports whose running replies have much left to write, more so with a higher `dpr`. At 0 both are the same. One failure ever puts a port last. `rp` counts that share of all texts kept there as stored, whatever they say.
