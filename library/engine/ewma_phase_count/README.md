# Longer guesses while few replies run

`ewma_phase_count al pc sb mn mx mr` gives `mn` to `mx` guesses by the average hit rate of all, which starts at 50%, while at most `sb` replies run, and `mn` above that. Nobody guesses while a single question has more than `pc` tokens to compute. One below `mr`% gets none, and its rate can't recover. A higher `al` slows the average. Unlike `phase_spec_count` it gives good guessers no more than others.
