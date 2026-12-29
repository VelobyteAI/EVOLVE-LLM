# Long prompts gathered

`prefill_hold hold_calls min_gather short_cut warm_share` holds prompts with over `short_cut` tokens to compute while fewer than `min_gather` wait and a shorter question is there, for at most `hold_calls` calls. The first in line counts in neither and isn't held, so a lone reply there isn't spared. Then all go, but one with under `warm_share` stored sits out beside one that begins alike.
