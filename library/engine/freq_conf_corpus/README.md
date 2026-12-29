# Strong matches in full, short ones by vote

`freq_conf_corpus` joins `conf_biased_corpus` and `freq_biased_corpus`: a match of `sl` tokens fills the allowance, one from `mo` on gives its length times `st`, and own ones within `nw` count `nb` longer. Own matches under `mo` still give up to `sc` tokens if `ag` percent of them go on alike; a single one always does. With `mo` 1 the vote never happens.

## Its numbers

`freq_conf_corpus.sb` is by how many tokens more another text has to agree than the question's own for its place to be taken. A higher value keeps to the own text; 0 lets any longer match win.

`freq_conf_corpus.md` is how many texts are kept, the one longest without a guess given up first. The open questions are among them, so ended ones stay only while `md` exceeds the open questions. A higher value finds more and makes each guess take longer.

`freq_conf_corpus.win` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
