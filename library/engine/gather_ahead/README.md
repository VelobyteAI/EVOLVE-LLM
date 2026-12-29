# A share, unless enough are waiting

`gather_ahead share min_ahead max_hold` starts the next call beside the one that is out if `share`% of its entries go on. While questions wait, `min_ahead` must go on too, but from `max_hold` waiting it always starts, even if none goes on; that counts questions, not time. A higher `max_hold` holds more calls back; with 1 `min_ahead` does nothing. With nobody waiting it is `enough_ahead`.
