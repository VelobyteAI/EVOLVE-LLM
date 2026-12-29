# Stored text first, until a queue builds up

`writers_band_order wait streak fresh age` is `writers_lpm_order` with twice `wait` as its limit while the queue is calm. If a new question has waited `wait` calls, or there was a new one in `streak` answers in a row, those below the limit go by tokens to compute over the squared wait, and `fresh` and `age` do nothing. Raising `wait` and `streak` keeps it longer with the stored text.
