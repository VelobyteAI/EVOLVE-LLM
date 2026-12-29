# The least useful texts go first

`gives_by_worth memory rule worth over least grow long reads waits thinker` is `gives_way` with `comes_home`, but of texts nobody owns, those go first that the score `worth` puts lowest; homes of waiting questions go last. More `reads` frees room for more new questions at once and loses more texts. With `waits` above 0, however high, new questions leave such homes free and may wait; it needs `sharing_by`.

## Its numbers

`gives_by_worth.over` lets a new question go to the free sequence that alone holds most of its text, if at most `over` tokens at the end of that text differ; these are overwritten. Higher finds more such homes, also in texts that others could still use. 0 turns this and `least` off. It changes where a question goes, not who goes.

`gives_by_worth.least` is the percentage of a stored text that a new question must share to be sent to its sequence, beside the bound `over` on the tokens that differ. Higher asks for more in common, so fewer questions go to such a home and fewer texts are overwritten; 0 leaves only `over` to decide. With `over` 0 it does nothing. Up to 100.

`gives_by_worth.grow` is how many further tokens each question is counted with when the engine checks whether all texts fit in the shared memory, at most up to its own end. Higher makes room earlier: unused texts go sooner, fewer new questions come in, and the youngest begun ones may lose their text and be read again. 0 counts texts as they are now, a very high number whole replies.

`gives_by_worth.long` is how many guessed tokens a question may send in a call, as reckoned when the engine checks whether the oldest question still fits. It limits nothing itself: it must cover the longest guess of `thinker`. A value above that only keeps a little more room free.
