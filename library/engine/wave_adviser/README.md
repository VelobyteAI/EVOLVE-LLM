# Long prompts in waves

`wave_adviser decode_waves short_cut warm_share` keeps prompts with more than `short_cut` tokens to compute out for up to `decode_waves` calls while shorter questions behind the first in line are there; a lone reply isn't spared. Then one call takes all with `warm_share` tokens stored, but only one without. The first in line always goes, and nothing bounds the tokens. Raising `decode_waves` holds prompts back longer.
