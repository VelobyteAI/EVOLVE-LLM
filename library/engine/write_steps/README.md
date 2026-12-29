# Save in steps

`write_steps tokens` saves a text while it is computed only once the store lacks at least `tokens` of it, and when it leaves its sequence whatever is missing, even one token. Raising `tokens` saves a growing text less often, and short new ones only when they leave. With 0 or 1 it is `write_both`. `tiered_write` has a least length and wants a least gain when a text leaves, too.
