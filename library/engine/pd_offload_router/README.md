# Long prompts to the second port

`pd_offload_router min_prompt max_wait max_queued min_ratio` knows two places: 1 if at least `min_prompt` tokens and `min_ratio` percent of the prompt are unread there, fewer than `max_wait` questions wait and at most `max_queued` tokens; else 0. Half of all text kept at 1 counts as read, whatever it says; once that covers the prompt, 0 gets it. After one failed reply 1 gets nothing.
