# Begun prompts first, then as the queue demands

`writers_piece_order pm sl bc fw aw` is `writers_band_order` with one more group: new questions with at least `pm` tokens stored go before the others, fewest to compute first, and only waits of twice `sl` calls go before them. So prompts already read in part are finished first, but a shared opening counts the same. Raising `pm` lets fewer jump ahead.
