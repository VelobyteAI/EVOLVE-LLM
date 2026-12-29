# Waves with a cost instead of tokens

`roofline_wave_adviser low high bud qd cut warm hit` is `lpm_wave_adviser` with a cost: the tokens to compute, plus their number times itself and twice the stored text, divided by `qd`. `bud` and `cut` are held against it. A small `qd` makes long texts dear, and a long running reply may then exceed `cut` and count as a long prompt.
