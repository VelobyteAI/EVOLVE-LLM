# Stored text only if it is a good share

`lpm_ratio_router hit_min_pct quad_div owed_weight rem_pct kv_weight tail_weight` is like `ewma_tail_router`, but an unread token counts 16 times a waiting one, stored text counts only from `hit_min_pct` percent of the prompt up, and long prompts cost more than in proportion; a higher `quad_div` weakens that. With `rem_pct` above 0 unrelated texts count as stored too. One failure ever puts a port last.
