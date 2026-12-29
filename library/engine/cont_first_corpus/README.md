# Copy from where the most text follows

`cont_first_corpus` is `deep_order_corpus` with another ranking: among other texts' matches of `tr` tokens or more, the one with more text behind it wins, up to `mc` tokens, and only then the longer match. That allows long guesses, at the price of passing over closer matches. An own match counts as having full room, and `st` works only if `mo` is below `tr`.

## Its numbers

`cont_first_corpus.so` is the longest agreement that is looked for, in tokens. Longer ones count as that long, so a higher value tells them apart and compares longer. In the question's own text the first place that reaches it ends the search. If `tr` is above it, no match reaches `tr`.

`cont_first_corpus.sb` is the lead of the question's own match. If both have `tr` tokens or more, another text wins only with `mc` tokens behind its place and over `sb` more that agree. An own match below `tr` loses to any other that reaches it. A higher value keeps to the own text.

`cont_first_corpus.nw` is how many tokens before the end of the question's own text a place may lie and still count as `nb` tokens longer. A higher value favours more places. With `nb` 0 it does nothing.

`cont_first_corpus.nb` is how many tokens longer a place near the end of the question's own text counts, when own places are compared. A higher value prefers recent text to a longer match further back; 0 only goes by length.

`cont_first_corpus.md` is how many texts are kept, the one longest without a guess given up first. The open questions are among them, so ended ones stay only while `md` exceeds the open questions. A higher value finds more and makes each guess take longer.

`cont_first_corpus.win` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
