# Length first, room to copy second

`order_first_corpus sm cl hi tr so gt gp st ma mc md win` is `tight_cont_corpus` ranking by length first; own matches win ties. From `tr` up, others with under `ma` tokens after them rank lower; `mc` breaks ties. The gate raises `cl` to `hi`, never `sm`; `st` acts below `tr`.

## Its numbers

`order_first_corpus.hi` is how many tokens have to agree instead of `cl` for a question with a poor record, and for any question right after a call that gave no answer. A higher value guesses more rarely then.

`order_first_corpus.so` is the longest agreement that is looked for, in tokens. Longer ones count as that long, so a higher value tells them apart and compares longer. In the question's own text the first place that reaches it ends the search. If `tr` is above it, no match reaches `tr`.

`order_first_corpus.gt` is how many tokens a question may have guessed before its record counts; until then `cl` holds. A higher value judges later and more surely.

`order_first_corpus.gp` is the percentage of right guesses below which a question needs `hi` agreeing tokens instead of `cl`. A higher value is stricter; with 0 no record is too poor.

`order_first_corpus.md` is how many texts are kept, the one longest without a guess given up first. The open questions are among them, so ended ones stay only while `md` exceeds the open questions. A higher value finds more and makes each guess take longer.

`order_first_corpus.win` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
