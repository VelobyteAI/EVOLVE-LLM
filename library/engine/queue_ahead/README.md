# Waiting questions count towards the share

`queue_ahead share min_ahead wait_trigger wait_weight` starts the next call if `min_ahead` entries go on and they make up `share`% of those that are out, where each waiting question counts as `wait_weight`% of one. From `wait_trigger` waiting it always starts, and 0 turns that off. So a queue makes calls overlap sooner, the opposite of `waiting_scaled_ahead`: new questions get in early, but groups stay split.
