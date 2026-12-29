# Two calls going for a few questions

`async_ahead max_batch` sends the next call while the last is out, naming the token still to come, if the callable takes such names. It does so only while no question waits: with more than `max_batch` open, or just after a new one came, calls go one by one. Raising `max_batch` lets more share a call. Each question gets one token a call, and prompts go whole. It takes no other parts; `overlapped` takes an adviser.
