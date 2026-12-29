# A sum of wanted, uses and length

`wanted_lfu_lru want use div` keeps texts with a high sum: `want` per token a waiting question shares, `use` per use, and the length over `div`. Raising `div` makes length count less. Time hardly counts: 65536 steps unused take off one point, so a text used often stays though nobody needs it any more. `cost_lfu_lru` puts wanted texts before all others instead of adding up.
