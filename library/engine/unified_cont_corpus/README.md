# One measure for own and other texts

`unified_cont_corpus mo tr so st mc sb md win` is `tight_cont_corpus` without the gate, and ranks the own text like the others: from `tr` tokens on, by what follows, up to `mc`. So a near repeat in the own text loses to a place with more after it. `sb` settles only near ties; a higher `mc` favours places far from the end.

## Its numbers

`unified_cont_corpus.mo` is how many tokens at the end of the question's text have to agree with a place before the tokens behind that place are guessed. A lower value guesses more often, and is wrong more often.

`unified_cont_corpus.so` is the longest agreement that is looked for, in tokens. Longer ones count as that long, so a higher value tells them apart and compares longer. If `tr` is above it, no match reaches `tr`.

`unified_cont_corpus.st` is how many tokens at most a match shorter than `tr` guesses for each that agreed. A higher value guesses longer, and wrongly more often. It does nothing if `mo` isn't below `tr`.

`unified_cont_corpus.md` is how many texts are kept, the one longest without a guess given up first. The open questions are among them, so ended ones stay only while `md` exceeds the open questions. A higher value finds more and makes each guess take longer.

`unified_cont_corpus.win` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
