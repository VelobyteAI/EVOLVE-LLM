# Save when a text is computed

`write_through` saves a text with the call that computes it, if the store lacks part of it, and nothing when it leaves its sequence. In stores such as `shelved` a running reply is saved in every call; `write_steps` or `min_write_through` do that less often. In `rests_in_order` it saves only new prompts, once they are read, and never a reply; take `write_both` there.
