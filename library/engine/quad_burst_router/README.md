# Crowded ports cost more and more

`quad_burst_router short_prefill decode_protect owed_weight rem_pct kv_weight quad_weight fail_weight trip_rate` is `cost_aware_router` with other penalties: not `tail_weight` per waiting question, but `quad_weight` times the square of all open ones, per sequence; and `fail_weight` per failure. Waiting tokens still count. Only from 4 ended replies on, with over `trip_rate` percent failed, does a port come last.
