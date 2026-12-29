# Nearly finished replies first

`apex_adviser prefill_budget finish_cut dup_share` prefers questions with at most 16 tokens to compute, first those with at most `finish_cut` left to write, then the rest by stored text and waiting. `prefill_budget` bounds only the rest, by whole prompts; one above it goes only as the oldest. With under `dup_share` stored it waits for one that begins alike. In `rests_in_order` replies go on anyway.
