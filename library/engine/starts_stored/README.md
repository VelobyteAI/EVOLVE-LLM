# Stored texts cost no budget

`starts_stored` is `starts_within`, but text it believes in a store costs nothing of `tokens`, up to `loads` tokens a call. It remembers `texts` texts that left a sequence, `kept` tokens in all; with any of these at 0 it believes nothing. A newer one replaces one that differs only in its last `less`. More `behind` also trusts texts that go on differently. If the store lost one, the call reads more than `tokens`.

## Its numbers

`starts_stored.over` lets a new question go to the free sequence that alone holds most of its text, if at most `over` tokens at the end of that text differ; these are overwritten. Higher finds more such homes, also in texts that others could still use. 0 turns this and `least` off. It changes where a question goes, not who goes.

`starts_stored.least` is the percentage of a stored text that a new question must share to be sent to its sequence, beside the bound `over` on the tokens that differ. Higher asks for more in common, so fewer questions go to such a home and fewer texts are overwritten; 0 leaves only `over` to decide. With `over` 0 it does nothing. Up to 100.

`starts_stored.grow` is how many further tokens each question is counted with when the engine checks whether all texts fit in the shared memory, at most up to its own end. Higher makes room earlier: unused texts go sooner, fewer new questions come in, and the youngest begun ones may lose their text and be read again. 0 counts texts as they are now, a very high number whole replies.

`starts_stored.long` is the most guessed tokens a question may send in one call; what `count` allows beyond it is cut off, and `count` doesn't learn of it. 0 turns guessing off. The engine also keeps room in the shared memory for that many when it checks whether the oldest question still fits, so higher asks for a little more room.

`starts_stored.share` is the percentage of `tokens` that counts when unused texts are given up for new questions: room is made only for as many as could start reading within it. Higher gives up more texts at once, lower keeps them longer. With 0 nothing is given up for new questions except for the oldest; others come in only where there is room already. Up to 100.

`starts_stored.waits` is a switch: above 0, however high, a new question leaves a free sequence that suits a waiting one better, and waits itself if there is no other. With 0 it takes any free one, so a text that somebody would have gone on from may be lost.

`starts_stored.reach` is how many tokens a question may take over from a sequence that is still being computed. Pieces need that, as each goes on from the last. 4294967295 is no bound. 0 takes over none and turns pieces off: prompts go whole, `first` isn't asked, and only sequences at rest are copied from. If the call it started from fails, the question is asked once more.
