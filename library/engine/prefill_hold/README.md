# Long prompts gathered

`prefill_hold hold_calls min_gather short_cut warm_share` holds new prompts with over `short_cut` tokens to compute while fewer than `min_gather` wait and a shorter question is there, for at most `hold_calls` calls. The oldest counts in neither and isn't held, so a lone reply isn't spared. Then all go, but one with under `warm_share` stored waits for one alike. In `rests_in_order` begun prompts go on anyway.
