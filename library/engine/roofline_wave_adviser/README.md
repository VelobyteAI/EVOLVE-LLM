# Waves with a cost instead of tokens

`roofline_wave_adviser low_waves high_waves cost_budget quad_div short_cut warm_min hit_pct` is `lpm_wave_adviser` with a cost: the tokens to compute, plus their number times itself and twice the stored text, divided by `quad_div`. `cost_budget` and `short_cut` are held against it. A small `quad_div` makes long texts dear, and a long running reply may then exceed `short_cut` and count as a long prompt.
