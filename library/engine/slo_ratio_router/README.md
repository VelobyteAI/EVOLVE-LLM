# Stored share, sparing long replies

`slo_ratio_router hit_min_pct quad_div short_prefill decode_protect owed_weight rem_pct kv_weight tail_weight` is `lpm_ratio_router` with one more cost: new prompts above `short_prefill` tokens avoid ports whose running replies have much left to write, more so with a higher `decode_protect`. At 0 both are the same. It knows no time limits. One failure ever puts a port last.
