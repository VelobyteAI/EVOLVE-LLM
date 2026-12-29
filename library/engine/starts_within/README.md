# Room only for those who can start

`starts_within` is `gives_by_worth` around `hearing_parts`, with `shared_budget tokens` as feed and guesses cut to `long`. It frees room only for new questions that `share` percent of `tokens` can start: a higher `share` frees more at once, a lower one keeps more texts. It takes a `rule` for who comes in, a `worth` for texts, an `adviser`, `first`, `gather`, a `guesser` that hears and a `count`.

## Its numbers

`starts_within.over` lets a new question go to the free sequence that alone holds most of its text, if at most `over` tokens at the end of that text differ; these are overwritten. Higher finds more such homes, also in texts that others could still use. 0 turns this and `least` off. It changes where a question goes, not who goes.

`starts_within.least` is the percentage of a stored text that a new question must share to be sent to its sequence, beside the bound `over` on the tokens that differ. Higher asks for more in common, so fewer questions go to such a home and fewer texts are overwritten; 0 leaves only `over` to decide. With `over` 0 it does nothing. Up to 100.

`starts_within.grow` is how many further tokens each question is counted with when the engine checks whether all texts fit in the shared memory, at most up to its own end. Higher makes room earlier: unused texts go sooner, fewer new questions come in, and the youngest begun ones may lose their text and be read again. 0 counts texts as they are now, a very high number whole replies.

`starts_within.waits` is a switch: above 0, however high, a new question leaves a free sequence that suits a waiting one better, and waits itself if there is no other. With 0 it takes any free one, so a text that somebody would have gone on from may be lost.

`starts_within.reach` is how many tokens a question may take over from a sequence that is still being computed. Pieces need that, as each goes on from the last. 4294967295 is no bound. 0 takes over none and turns pieces off: prompts go whole, `first` isn't asked, and only sequences at rest are copied from. If the call it started from fails, the question is asked once more.
