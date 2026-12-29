# Fewest tokens to compute first

`shortest_prefill` lets the question go first that has the fewest tokens to compute, so stored text helps. Waiting doesn't count: a long prompt waits in `rests_in_order` until it is the oldest, and with one call at a time perhaps for ever. In `ranking` a reply counts as one token, so a new question that is stored whole goes before it; `begun_first` around it prevents that. In `rests_in_order` replies stay anyway.
