# Longer matches for questions that guess badly

`fallback_order_corpus` is `cont_first_corpus` with a shortest match that depends on the question: `lo` at first, but `hi` once it has guessed `gt` tokens and while under `gp` percent were right. Raising `gp` makes it stricter, `gt` more patient. `tr` stays fixed, unlike in `adaptive_order_corpus`; above it `st` does nothing.

## Its numbers

`fallback_order_corpus.hi` is how many tokens have to agree instead of `lo` for a question with a poor record, and for any question right after a call that gave no answer. A higher value guesses more rarely then.

`fallback_order_corpus.so` is the longest agreement that is looked for, in tokens. Longer ones count as that long, so a higher value tells them apart and compares longer. In the question's own text the first place that reaches it ends the search. If `tr` is above it, no match reaches `tr`.

`fallback_order_corpus.mc` is how many tokens behind a place count when places are compared; more make no difference. For matches of `tr` tokens or more it counts before the length, for shorter ones only between equally long ones. A higher value favours places far from the end of their text and searches longer.

`fallback_order_corpus.sb` is the lead of the question's own match. If both have `tr` tokens or more, another text wins only with `mc` tokens behind its place and over `sb` more that agree. An own match below `tr` loses to any other that reaches it. A higher value keeps to the own text.

`fallback_order_corpus.nw` is how many tokens before the end of the question's own text a place may lie and still count as `nb` tokens longer. A higher value favours more places. With `nb` 0 it does nothing.

`fallback_order_corpus.nb` is how many tokens longer a place near the end of the question's own text counts, when own places are compared. A higher value prefers recent text to a longer match further back; 0 only goes by length.

`fallback_order_corpus.md` is how many texts are kept, the one longest without a guess given up first. The open questions are among them, so ended ones stay only while `md` exceeds the open questions. A higher value finds more and makes each guess take longer.

`fallback_order_corpus.win` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
