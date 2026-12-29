# Begun prompts first, then as the queue demands

`writers_piece_order least wait streak fresh age` is `writers_band_order` with one more group: new questions with at least `least` tokens stored go before the others, fewest to compute first, and only waits of twice `wait` calls go before them. So prompts already read in part are finished first, but a shared opening counts the same. Raising `least` lets fewer jump ahead.
