# A few long prompts, by cost

`piece_budget_adviser bud qd mp cut warm hit` is `prefill_budget_adviser` by a cost: tokens to compute, plus these times the sum of them and twice the stored ones, over `qd`. A small `qd` makes long texts dear, and a long reply may then count as a prompt. Prompts with `warm` tokens and `hit` percent stored don't count for `mp`.
