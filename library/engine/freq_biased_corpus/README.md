# Copy from any text, short matches by vote

`freq_biased_corpus` is `biased_corpus` with a last resort: if the own match is shorter than `mo`, it still guesses up to `sc` tokens when `ag` percent of the equally long own matches go on with the same token. A single match always agrees with itself, and a longer match elsewhere that is still under `mo` silences the vote. Raising `sc` risks more wrong tokens.

## Its numbers

`freq_biased_corpus.mx` is the longest agreement that is looked for, in tokens; the first place that reaches it ends the search. It also bounds a guess, to `mx` times `st` tokens. A higher value tells long matches apart and allows longer guesses.

`freq_biased_corpus.st` is how many tokens at most a match guesses for each that agreed. A higher value guesses longer, and wrongly more often.

`freq_biased_corpus.sb` is by how many tokens more another text has to agree than the question's own for its place to be taken. A higher value keeps to the own text; 0 lets any longer match win.

`freq_biased_corpus.md` is how many texts are kept, the one longest without a guess given up first. The open questions are among them, so ended ones stay only while `md` exceeds the open questions. A higher value finds more and makes each guess take longer.

`freq_biased_corpus.win` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
