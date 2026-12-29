# Work divided by waiting

`writers_ratio_order mw ow wb` puts replies first, then new questions with the least work: tokens to compute, plus `ow` times the allowed reply and `mw` for each percent not stored. The work is divided by 1 plus `wb` sixteenths per call waited. Raising `wb` brings long prompts in sooner and holds short ones up; with 0 waiting doesn't count.
