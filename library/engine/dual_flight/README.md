# Two calls with different questions

`dual_flight max_batch` keeps up to two calls out, each with other questions, so a new one can start while a call is out. Raising `max_batch` lets more questions share a call; at most twice that many run, and the rest wait in order of arrival. A question waits for its answer before it goes on, so no names for tokens to come are needed, unlike `async_ahead`. Prompts go whole. It takes no other parts.
