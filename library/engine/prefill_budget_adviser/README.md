# A few long prompts in each call

`prefill_budget_adviser token_budget max_prefills short_cut warm_share` has no waves. A call takes up to `max_prefills` prompts with over `short_cut` tokens to compute, if all its tokens fit `token_budget`. The oldest counts but always goes. One with under `warm_share` stored waits for one that begins alike. In `running_ahead` and `rests_in_order` it counts whole prompts, not pieces, and begun ones go anyway.
