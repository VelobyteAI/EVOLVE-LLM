# Work divided by waiting

`writers_ratio_order miss out wait` puts replies first, then new questions with the least work: tokens to compute, plus `out` times the allowed reply and `miss` for each percent not stored. The work is divided by 1 plus `wait` sixteenths per call waited. Raising `wait` brings long prompts in sooner and holds short ones up; with 0 waiting doesn't count.
