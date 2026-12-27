# answering_sharing_worth

**[`answering_sharing_hearing`](../answering_sharing_hearing) for chats that come back to a full memory.** There the texts at rest are given back in the order of their sequences. Here a rule says how much each is worth, and the least worthy goes first ([`gives_by_worth`](../../../../library/engine/gives_by_worth)). The rule is `least_recent`: the text that has rested longest. The text that a waiting question goes on from is given back last.

`comes_home` stands inside `gives_by_worth`, so its two numbers stand there too. [`rides_apart`](../../../../library/engine/rides_apart) isn't used: a reply under way may ride in the call with new prompts.
