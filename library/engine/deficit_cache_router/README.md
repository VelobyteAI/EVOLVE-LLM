# Turns by work given out

`deficit_cache_router decay_pct deficit_weight cache_weight out_weight` avoids ports that lately got much work per sequence. A higher `decay_pct` remembers longer, counted in questions, not time. `deficit_weight` weighs that work, `cache_weight` unread prompt tokens, `out_weight` tokens still to be written. Half of all tokens kept at a port count as stored, whatever they say. One failure ever puts a port last.
