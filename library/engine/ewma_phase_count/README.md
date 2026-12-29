# Longer guesses while few replies run

`ewma_phase_count al pc sb mn mx mr` gives `mn` to `mx` guesses by the average hit rate of all while at most `sb` replies run, and `mn` above that. Nobody guesses while a single question has more than `pc` tokens to compute, and one below `mr`% never does again. A higher `al` makes the average slower; unlike `phase_spec_count` it doesn't give good guessers more than others, and it has no budget.
