# Save at every chance

`write_both` saves whenever the store lacks part of a text, even one token, both with the call that computes it and when it leaves its sequence. It has no numbers to set. A text that grows is saved again each time it is asked about; `write_steps` with a higher number does that less often, and with 0 or 1 is the same. `write_through` saves only with the call.
