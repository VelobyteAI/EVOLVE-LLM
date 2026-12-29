# One length for computed texts, one for leaving

`tiered_write min_through min_back min_gain` saves a text while it is computed from `min_through` tokens on, and when it leaves its sequence from `min_back` on. Both times the store must lack `min_gain` of them; raising that loses small additions. A high `min_through` with a low `min_back` saves most texts late. In `rests_in_order` `min_through` holds only for new prompts; replies are saved only when they leave.
