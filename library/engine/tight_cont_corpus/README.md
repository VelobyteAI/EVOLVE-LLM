# Good enough matches go by what follows

`tight_cont_corpus lo hi tr so gt gp st mc sb md win` ranks other texts' matches of `tr` tokens by what follows, up to `mc`, then by length, and guesses all it may. If under `gp` percent of `gt` or more guesses were right, a match needs `hi` tokens, not `lo`. Own matches keep a lead of `sb`.
