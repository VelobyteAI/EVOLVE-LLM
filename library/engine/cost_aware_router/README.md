# Load per sequence, sparing long replies

`cost_aware_router spf dpr ow rp kw tw` is `ewma_tail_router` with one more cost: a new prompt above `spf` tokens avoids ports whose running replies have much left to write, more so with a higher `dpr`. At 0 both are the same. One failure ever puts a port last. `rp` counts that share of all texts kept there as stored, whatever they say.

## Its numbers

`cost_aware_router.ow` is how much each token weighs that a port's running replies still have to write, against 1 for each waiting and unread token. A higher value avoids ports whose replies have much left.

`cost_aware_router.kw` is how much each token weighs that the open questions of a port hold, against 100 for each waiting token. A higher value avoids ports with long texts; 0 leaves them out.

`cost_aware_router.tw` is how much each waiting question weighs while all sequences of a port are taken. A higher value avoids queues more. A port with twice as many questions as sequences comes behind the others whatever `tw` is.
