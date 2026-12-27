# answering_sharing_hearing

**[`answering_sharing_home`](../answering_sharing_home) for a callable that has further tokens of its replies ready.** Such a callable reports them at the end of its answers, as [guesses of its own](../../../vendor/CALLABLE.md). The engine sends them back in the next call, up to 16 for each reply. So each reply gets on by as many tokens as are ready for it, and none waits for the slowest.

A question that comes in starts a second call at once ([`queue_ahead`](../../../../library/engine/queue_ahead)). Replies that are under way stay out of that call ([`rides_apart`](../../../../library/engine/rides_apart)): one that rode in it would be a token past its own report. All else is as on the other page.

Have the callable state `draws` as 0. If it reports nothing, a reply gets one token a call: take `answering_sharing_drawn` or `answering_sharing_home` there.

It has not served a real model yet.
