# Long prompts to the second port

`pd_offload_router min_prompt max_wait max_queued min_ratio` knows two places: 1 if at least `min_prompt` tokens and `min_ratio` percent of the prompt are unread there, fewer than `max_wait` questions wait and at most `max_queued` tokens; else 0. It is meant for `prefilling`, which shows it no stored texts, so `min_ratio` does nothing there. Unlike `by_length` it spares a full port. Further ports get nothing.
