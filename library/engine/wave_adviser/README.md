# Long prompts in waves

`wave_adviser decode_waves short_cut warm_share` keeps new prompts with more than `short_cut` tokens to compute out for up to `decode_waves` calls while shorter questions besides the oldest are there; a lone reply isn't spared. Then one call takes all with `warm_share` tokens stored, but only one without. The oldest always goes, and nothing bounds the tokens. In `rests_in_order` begun prompts go on in every call.
