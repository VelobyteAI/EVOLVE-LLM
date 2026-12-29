# Rate of use times length, over time unused

`slo_decay_evict div floor half want` keeps texts by uses per age times length over `div`, over time unused plus `half`; those a question waits for stay longest, by `want` per shared token. Raising `floor` damps young texts, `div` makes length count less, `half` time. Unlike in `s3fifo_evict` a text used once has no group of its own. Texts long unused are all 0, so nothing tells them apart.
