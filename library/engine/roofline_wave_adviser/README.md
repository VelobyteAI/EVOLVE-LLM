# Waves with a cost instead of tokens

`roofline_wave_adviser low high bud qd cut warm hit` is `lpm_wave_adviser` with a cost: the tokens to compute, plus their number times itself and twice the stored text, divided by `qd`. `bud` and `cut` are held against it. A small `qd` makes long texts dear, and a long running reply may then exceed `cut` and count as a long prompt.

## Its numbers

`roofline_wave_adviser.low` is how many calls without long prompts lie between two that take them, while there are no more questions than sequences. A higher value spares running replies and delays prompts.

`roofline_wave_adviser.high` is how many calls without long prompts lie between two that take them, once there are more questions than sequences. A higher value spares running replies and delays prompts, just when many wait.

`roofline_wave_adviser.warm` is how many stored tokens a long prompt needs, beside `hit` percent, to go in any call. By it also a question with less stored sits out beside one that begins alike for that long, and a sequence is given up sooner if another begins like it. A higher value lets fewer prompts go early.

`roofline_wave_adviser.hit` is what percentage of a long prompt has to be stored, beside `warm` tokens, for it to go in any call. A higher value makes more of them wait for the calls that take long prompts.
