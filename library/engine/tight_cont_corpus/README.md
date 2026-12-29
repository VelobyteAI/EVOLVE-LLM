# Good enough matches go by what follows

`tight_cont_corpus low_order high_order trust_order search_order gate_tried gate_pct stretch min_cont self_bias max_docs window` ranks other texts' matches of `trust_order` tokens by what follows, up to `min_cont`, then by length, and guesses all it may. If under `gate_pct` percent of `gate_tried` or more guesses were right, a match needs `high_order` tokens, not `low_order`. Own matches keep a lead of `self_bias`.
