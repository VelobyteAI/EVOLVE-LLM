# Rate of use times length, over time unused

`slo_decay_evict qd af hl dw` keeps texts by uses per age times length over `qd`, over time unused plus `hl`; those a question waits for stay longest, by `dw` per shared token. Raising `af` damps young texts, `qd` makes length count less, `hl` time. Unlike in `s3fifo_evict` a text used once has no group of its own. Texts long unused are all 0, so nothing tells them apart.
