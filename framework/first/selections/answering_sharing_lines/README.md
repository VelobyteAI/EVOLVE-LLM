# answering_sharing_lines

**[`answering_sharing_hearing`](../answering_sharing_hearing) for a server where new prompts keep coming in while many replies are being written.** There a reply that has just got its tokens can share its next call with new prompts, and then it waits until they are read. Here prompts are read in one call and replies are written in the other ([`two_lines`](../../../../library/engine/two_lines)).

* **While prompts are being read,** the next call takes replies only, and the first token of a prompt that is read to its end.
* **While replies are being written,** the next call takes new prompts if there are any with room, and the replies wait for the call after it.
* **If nothing is out,** the replies go first and the prompts right behind them.
* **With no prompt waiting, or nothing but prompts,** both calls are used as on the other page.

**What should show it:** the longest pause within a reply, and the time between two tokens of a reply while prompts come in. **What it costs:** each call is smaller, so there are more of them. A callable that computes one call after the other still lets a reply wait for a prompts call that was sent before it.

**What it doesn't do:** if the oldest question of all is itself a prompt that is still being read, its next piece rides with the replies. A prompt without room waits as before.

It has not served a real model yet.
