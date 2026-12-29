# A share, unless enough are waiting

`gather_ahead share min_ahead max_hold` starts the next call beside the one that is out if `share`% of its entries go on. While questions wait, `min_ahead` must go on too, but from `max_hold` waiting it always starts; that counts questions, not time. In `running_ahead` those without a free place count too, so a long queue always starts it; in `rests_in_order` they don't. A higher `max_hold` holds more calls back.
