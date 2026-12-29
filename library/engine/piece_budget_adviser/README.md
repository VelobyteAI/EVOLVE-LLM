# A few long prompts, by cost

`piece_budget_adviser cost_budget quad_div max_prefills short_cut warm_share hit_pct` is `prefill_budget_adviser` by a cost: tokens to compute, plus these times the sum of them and twice the stored ones, over `quad_div`. A small `quad_div` makes long texts dear, and a long reply may then count as a prompt. Prompts with `warm_share` tokens and `hit_pct` percent stored don't count for `max_prefills`.
