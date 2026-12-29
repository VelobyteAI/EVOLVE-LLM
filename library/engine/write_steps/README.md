# Save in steps

`write_steps tokens` saves a text while it is computed only once the store lacks at least `tokens` of it, and when it leaves its sequence whatever is missing, even one token. Raising `tokens` writes less often during a reply. With 0 or 1 it is `write_both`. In `rests_in_order` replies are saved only when they leave, and `tokens` only decides which new prompts are saved as soon as they are read.
