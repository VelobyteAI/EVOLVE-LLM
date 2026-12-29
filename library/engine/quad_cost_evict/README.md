# Used once out by age, long texts dear

`quad_cost_evict mf ld qd hl dw` is `s3fifo_evict` with a further worth for long texts, the squared length over `qd`, also for texts used at most once. Raising `qd` or `ld` makes length count less, `mf` lets more uses count, `hl` makes time count less. Among texts that all have `mf` uses or more, only length and time decide. Texts a question waits for stay longest, even with `dw` 0.
