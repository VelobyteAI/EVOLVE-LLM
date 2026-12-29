# A few long prompts in each call

`prefill_budget_adviser token_budget max_prefills short_cut warm_share` lets a call take up to `max_prefills` prompts with over `short_cut` tokens to compute, if each fits `token_budget` whole with all tokens before it. Shorter questions are not held back. The first in line counts but always goes. One with under `warm_share` stored sits out beside one that begins alike. Unlike `wave_adviser` it has no waves.
