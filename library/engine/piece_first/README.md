# Begun prompts before untouched ones

`piece_first least order` puts replies first, then new questions with at least `least` tokens stored, fewest to compute first, then the rest by `order`. In `ranking` with one call at a time that finishes prompts read in pieces. In `rests_in_order` those keep their places anyway, so it only favours openings that others left. Raising `least` lets fewer jump ahead; for them waiting doesn't count.
