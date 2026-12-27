# answering_sharing_worth

**[`answering_sharing_lines`](../answering_sharing_lines) for chats that come back to a full memory.** There the texts at rest are given back in the order of their sequences. Here a rule says how much each is worth, and the least worthy goes first ([`gives_by_worth`](../../../../library/engine/gives_by_worth)). The rule is `least_recent`: the text that has rested longest. The text that a waiting question goes on from is given back last.

`comes_home` stands inside `gives_by_worth`, so its two numbers stand there too.

[`two_lines`](../../../../library/engine/two_lines) is in its place but switched off by its number, 0. With 1 or more, prompts are read in one call and replies are written in the other, as on the other page.

It has not served a real model yet.
