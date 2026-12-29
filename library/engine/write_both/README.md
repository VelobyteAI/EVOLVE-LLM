# Save at every chance

`write_both` saves whenever the store lacks part of a text, with the call that computes it and when it leaves its sequence. In stores such as `shelved` a running reply is saved again in every call; `write_steps` with a higher number does that less often, and with 0 or 1 is the same. In `rests_in_order` it saves a new prompt once it is read and a reply once, when it leaves its sequence.
