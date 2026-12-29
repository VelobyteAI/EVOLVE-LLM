# Stored text first, until a queue builds up

`writers_band_order sl bc fw aw` is `writers_lpm_order` with twice `sl` as its limit while the queue is calm. If a new question has waited `sl` calls, or there was a new one in `bc` answers in a row, those below the limit go by tokens to compute over the squared wait, and `fw` and `aw` do nothing. Raising `sl` and `bc` keeps it longer with the stored text.
