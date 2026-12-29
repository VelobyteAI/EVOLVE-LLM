# Nearly finished replies first

`apex_adviser prefill_budget finish_cut dup_share` takes the first in line, then questions with at most 16 tokens to compute, first those with at most `finish_cut` left to write, then the rest by stored text and waiting. `prefill_budget` bounds only the rest, by whole prompts; one above it goes only as the first in line. With under `dup_share` stored, a question sits out beside one that begins alike.
