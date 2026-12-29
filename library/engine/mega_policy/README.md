# Budgets that never give up a long text

`mega_policy token_budget prefix_share prefill_cut miss_draw` is `full_policy` that draws as `phase_draw` does. Besides, a question waits, and all behind it, if its sequence would lose a text of `prefix_share` tokens that no other holds, unless it stands first. That saves reading again, but new questions can wait for all running replies. Raising `token_budget` lets more prompts in. It takes no other parts.
