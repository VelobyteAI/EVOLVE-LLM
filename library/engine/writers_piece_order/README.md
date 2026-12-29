# Begun prompts first, then as the queue demands

`writers_piece_order least wait streak fresh age` is `writers_band_order` with one more group: new questions with at least `least` tokens stored go before the others, fewest to compute first, and only waits of twice `wait` calls go before them. In `ranking` with one call at a time that finishes prompts read in pieces. In `rests_in_order` those keep their places anyway, so it only favours openings that others left.
