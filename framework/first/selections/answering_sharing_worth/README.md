# answering_sharing_worth

**[`answering_sharing_hearing`](../answering_sharing_hearing) for chats that come back to a full memory.** There the texts at rest are given back in the order of their sequences. Here a rule says how much each is worth, and the least worthy goes first ([`gives_by_worth`](../../../../library/engine/gives_by_worth)). The rule is `least_recent`: the text that has rested longest. The text that a waiting question goes on from is given back last.

`comes_home` stands inside `gives_by_worth`, so its two numbers stand there too.

[`rides_apart`](../../../../library/engine/rides_apart) stands around the thinker with 1, as on the other page. A reply that is still in one call can go into the next by naming the token to come. It gets one token there, and its guesses, which come with the first call, are too late for it. As it is in a call again when that one is answered, this goes on. So as soon as a question that isn't under way goes, those under way stay out. They rest when their call is answered, and go into the next with their guesses.
