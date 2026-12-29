# Save what is computed, if it is worth it

`min_write_through min_len min_gain` is `write_through` with two bounds: a computed text is saved only if it has `min_len` tokens and the store lacks `min_gain` of them. A higher `min_gain` saves a running reply less often in stores such as `shelved`. When a text leaves its sequence nothing is saved, so its end may be lost. In `rests_in_order` only new prompts are saved and never a reply; take `tiered_write` there.
