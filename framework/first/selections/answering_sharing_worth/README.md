# answering_sharing_worth

**[`answering_sharing_hearing`](../answering_sharing_hearing) for chats that come back to a full memory.** There the texts at rest are given back in the order of their sequences. Here a rule says how much each is worth, and the least worthy goes first ([`gives_by_worth`](../../../../library/engine/gives_by_worth)). The rule is `least_recent`: the text that has rested longest. The text that a waiting question goes on from is given back last.

`comes_home` stands inside `gives_by_worth`, so its two numbers stand there too.

[`rides_apart`](../../../../library/engine/rides_apart) stands around the thinker with 1, as on the other page. A reply that is still in one call can go into the next by naming the token to come. It gets one token there, and what the callable has ready for it stays unused in that call. So while a question that isn't under way goes, those under way stay out. They rest when their call is answered, and go into the next with their guesses.

[`asks_nothing`](../../../../library/engine/asks_nothing) stands around all of it, switched on with 1. A question with more than one token still unread goes whole, as an entry that asks for no answer. A reply under way has one unread token each time, so it asks at once. In the next call its question goes with the last token alone. A callable that tells a call without waiting for entries that ask for nothing can answer the replies beside it while the prompt is still being read. With 0 prompts go in pieces, as on the other page. It takes a callable that lets nobody wait for such an entry: with one that waits, the replies beside a long prompt stand still until all of it is read.
