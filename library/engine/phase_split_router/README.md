# Readers by queue, writers by replies

`phase_split_router prefill_ratio decode_scale` places a question by waiting and unread tokens if its prompt is at least `prefill_ratio` times the tokens it may write. Any other goes by tokens left to write, plus `decode_scale` for each open question, and stored text doesn't count for it. A higher `prefill_ratio` moves more questions to the second rule. Only the scores differ: all ports take both kinds.
