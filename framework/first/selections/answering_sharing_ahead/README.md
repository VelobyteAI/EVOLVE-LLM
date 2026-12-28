# answering_sharing_ahead

**For tools, JSON and `/v1/completions` when more requests come at once than would fit if every text had room for its full length.** It answers what [`answering`](../../README.md#an-engine-that-answers-more-kinds-of-request) answers, and its texts share one memory.

It is the front of [`answering_sharing`](../../README.md#more-kinds-of-request-on-a-small-card) with the back of [`sharing_ahead`](../sharing_ahead). So it sends the next call while the last one is still being computed, guesses tokens and reads long prompts in pieces, which `answering_sharing` by itself doesn't. What that back costs, and when to leave it, stands on the page of `sharing_ahead`.

**What your callable needs** is what `answering_sharing` needs: it tells its memory, and one text of full length fits.

It has not served a real model yet.
