# Save when a text is computed

`write_through` saves a text with the call that computes it, if the store lacks part of it, even one token, and nothing when it leaves its sequence. It has no numbers to set. A text that grows is saved again each time it is asked about; `write_steps` or `min_write_through` do that less often. What is still missing when a text leaves is lost; `write_both` saves that too.
