# Copy from any text, all of it after a strong match

`conf_biased_corpus` is `biased_corpus`, but a match of `sl` tokens ends the search and fills the whole allowance; shorter ones from `mo` on give their length times `st`. In the question's own text a match within the last `nw` tokens counts `nb` tokens longer, so recent text wins. A low `sl` searches less and guesses more, but trusts chance matches.

## Its numbers

`conf_biased_corpus.sb` is by how many tokens more another text has to agree than the question's own for its place to be taken. A higher value keeps to the own text; 0 lets any longer match win.

`conf_biased_corpus.md` is how many texts are kept, the one longest without a guess given up first. The open questions are among them, so ended ones stay only while `md` exceeds the open questions. A higher value finds more and makes each guess take longer.

`conf_biased_corpus.win` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
