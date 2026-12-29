# Stored text only if it is a good share

`lpm_ratio_router hm qd ow rp kw tw` is like `ewma_tail_router`, but an unread token counts 16 times a waiting one, stored text counts only from `hm` percent of the prompt up, and long prompts cost more than in proportion; a higher `qd` weakens that. With `rp` above 0 unrelated texts count as stored too. One failure ever puts a port last.

## Its numbers

`lpm_ratio_router.ow` is how much each token weighs that a port's running replies still have to write, against 1 for each waiting token and 16 or more for each unread one. A higher value avoids ports whose replies have much left.

`lpm_ratio_router.kw` is how much each token weighs that the open questions of a port hold, against 100 for each waiting token. A higher value avoids ports with long texts; 0 leaves them out.

`lpm_ratio_router.tw` is how much each waiting question weighs while all sequences of a port are taken. A higher value avoids queues more. A port with twice as many questions as sequences comes behind the others whatever `tw` is.
