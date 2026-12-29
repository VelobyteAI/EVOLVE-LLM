# Among equal matches, the one with more to copy

`slot_deep_corpus mo sl st mc sb nw nb md win` is `slot_conf_corpus` that chooses, among equally long matches in other texts, the one with more tokens after it, counted up to `mc`. That avoids matches at the very end of a text, with little to copy. `mc` is no minimum, own matches ignore it, and raising it means longer searches.

## Its numbers

`slot_deep_corpus.mo` is how many tokens at the end of the question's text have to agree with a place before the tokens behind that place are guessed. A lower value guesses more often, and is wrong more often.

`slot_deep_corpus.sl` is how many agreeing tokens make a match certain: no longer one is looked for, and all that is allowed is guessed. A lower value guesses longer, but trusts chance matches.

`slot_deep_corpus.st` is how many tokens at most a match shorter than `sl` guesses for each that agreed. A higher value guesses longer, and wrongly more often. It does nothing if `mo` isn't below `sl`.

`slot_deep_corpus.sb` is by how many tokens more another text has to agree than the question's own for its place to be taken. A higher value keeps to the own text; 0 lets any longer match win.

`slot_deep_corpus.nw` is how many tokens before the end of the question's own text a place may lie and still count as `nb` tokens longer. A higher value favours more places. With `nb` 0 it does nothing.

`slot_deep_corpus.nb` is how many tokens longer a place near the end of the question's own text counts, when own places are compared. A higher value prefers recent text to a longer match further back. More than `sb` adds nothing, since the own sequence is searched as well.

`slot_deep_corpus.md` is how many texts are kept, the one longest without a guess given up first. The open questions are among them, so ended ones stay only while `md` exceeds the open questions. A higher value finds more and makes each guess take longer.

`slot_deep_corpus.win` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
