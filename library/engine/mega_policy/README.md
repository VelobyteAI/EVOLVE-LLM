# Budgets that never give up a long text

`mega_policy token_budget prefix_share prefill_cut miss_draw` is `full_policy` that draws as `phase_draw` does. Besides, a question waits, and all behind it, if its sequence would lose a text of `prefix_share` tokens that no other holds, unless it stands first. That saves reading again, but new questions can wait for all running replies. Raising `token_budget` lets more prompts in. It takes no other parts.

## Its numbers

`mega_policy.prefill_cut` is up to how many tokens to compute a question may draw several in one call; above it, it draws one. A higher value lets longer prompts go on writing in the call that reads them.

`mega_policy.miss_draw` is how many tokens beyond the first a question draws if its last two tokens haven't stood together before in its text. Otherwise it draws all that the port allows. A higher value gives longer and fewer calls.
