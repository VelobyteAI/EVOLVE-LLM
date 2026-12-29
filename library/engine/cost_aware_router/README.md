# Load per sequence, sparing long replies

`cost_aware_router short_prefill decode_protect owed_weight rem_pct kv_weight tail_weight` is `ewma_tail_router` with one more cost: a new prompt above `short_prefill` tokens avoids ports whose running replies have much left to write, more so with a higher `decode_protect`. At 0 both are the same. One failure ever puts a port last. `rem_pct` counts that share of all texts kept there as stored, whatever they say.
