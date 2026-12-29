# Smaller pieces the further a prompt is

`shrinking_chunk tokens` gives each request at most `tokens` times 4096, divided by 4096 plus the tokens of its text that are already computed: all of it at the start, half after 4,096, a quarter after 12,288. It suits calls that take longer the more text stands before the piece, but long prompts need more calls. As in `fixed_chunk` the limit is for each prompt, not for the call.
