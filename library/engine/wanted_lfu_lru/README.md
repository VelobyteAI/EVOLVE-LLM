# A sum of wanted, uses and length

`wanted_lfu_lru want_bonus use_weight len_div` keeps texts with a high sum: `want_bonus` per token a waiting question shares, `use_weight` per use, and the length over `len_div`. Raising `len_div` makes length count less. Time hardly counts: 65536 steps unused take off one point, so a text used often stays though nobody needs it any more. `cost_lfu_lru` puts wanted texts before all others instead of adding up.
