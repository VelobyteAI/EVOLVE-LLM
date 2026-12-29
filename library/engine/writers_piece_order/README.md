# Begun prompts first, then as the queue demands

`writers_piece_order pm sl bc fw aw` is `writers_band_order` with one more group: new questions with at least `pm` tokens stored go before the others, fewest to compute first, and only waits of twice `sl` calls go before them. So prompts already read in part are finished first, but a shared opening counts the same. Raising `pm` lets fewer jump ahead.

## Its numbers

`writers_piece_order.bc` is after how many calls in a row with a new question in the list the order stops going by stored text and goes by tokens to compute over the squared wait. A higher value goes by stored text for longer.

`writers_piece_order.fw` is how many sixteenths of a point each token to compute costs, against one point for each stored token. A higher value prefers short prompts to those with much stored. It counts only while the queue is calm, see `sl` and `bc`.

`writers_piece_order.aw` is how many points each call waited gains, against one for each stored token. A higher value brings those that waited sooner. It counts only while the queue is calm, see `sl` and `bc`.
