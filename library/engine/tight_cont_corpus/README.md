# Good enough matches go by what follows

`tight_cont_corpus lo hi tr so gt gp st mc sb md win` ranks other texts' matches of `tr` tokens by what follows, up to `mc`, then by length, and guesses all it may. If under `gp` percent of `gt` or more guesses were right, a match needs `hi` tokens, not `lo`. Own matches keep a lead of `sb`.

## Its numbers

`tight_cont_corpus.hi` is how many tokens have to agree instead of `lo` for a question with a poor record, and for any question right after a call that gave no answer. A higher value guesses more rarely then.

`tight_cont_corpus.so` is the longest agreement that is looked for, in tokens. Longer ones count as that long, so a higher value tells them apart and compares longer. In the question's own text the first place that reaches it ends the search. If `tr` is above it, no match reaches `tr`.

`tight_cont_corpus.st` is how many tokens at most a match shorter than `tr` guesses for each that agreed. A higher value guesses longer, and wrongly more often. It does nothing while the least agreement asked for isn't below `tr`.

`tight_cont_corpus.md` is how many texts are kept, the one longest without a guess given up first. The open questions are among them, so ended ones stay only while `md` exceeds the open questions. A higher value finds more and makes each guess take longer.

`tight_cont_corpus.win` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
