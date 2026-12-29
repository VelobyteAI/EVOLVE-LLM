# A few long prompts, by cost

`piece_budget_adviser bud qd mp cut warm hit` is `prefill_budget_adviser` by a cost: tokens to compute, plus these times the sum of them and twice the stored ones, over `qd`. A small `qd` makes long texts dear, and a long reply may then count as a prompt. Prompts with `warm` tokens and `hit` percent stored don't count for `mp`.

## Its numbers

`piece_budget_adviser.bud` is how much cost a call may hold, all that goes before it counted, when a long prompt joins; it joins whole or not at all. Replies and short prompts aren't stopped by it. A higher value lets more long prompts into a call and makes it longer.

`piece_budget_adviser.cut` is up to what cost a question isn't a prompt. One above it has to fit `bud` and `mp` and draws a single token. A higher value treats more prompts like replies, which may always go.
