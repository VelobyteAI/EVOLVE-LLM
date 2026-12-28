# answering_sharing_resting

**For more open chats than sequences, with a store in the callable.** A chat that rests gives its sequence to another. [`rests_chats`](../../../../library/engine/rests_chats) saves the end of its turn first, and the chat's next turn takes any free sequence and goes on from the store.

**The sequences are for the replies under way, the store is for those that rest.** So the callable should offer few sequences, and as many places as there may be chats at rest. The memory that `whole` names has to leave out what the places need.

* **512 is the longest reply that may come back in other words.** Many clients don't send a reply back as it was. The next prompt then leaves the saved text before the last reply, so the callable has to keep a state near the end of the last prompt along with the text. A text that would lose no more than 512 tokens isn't saved.
* It takes the first store that the callable offers. Without one it saves nothing.
* `most_wanted` decides what goes when the store is full: first what no waiting question starts with. If the store is too small for the chats at rest, most of them still find nothing.
* `write_back` saves the ends of turns only, no prompts.
* 1,024 texts are remembered to make the first piece of a returning chat long enough to reach what is stored.
* [`waits_in_order`](../../../../library/engine/waits_in_order) decides who goes first, and [`warm_first`](../../../../library/engine/warm_first) is its order: those who have at least half of their question kept, then the others, both by arrival. A text that has left its sequence counts as kept. It remembers such texts itself, without a limit here, and doesn't ask the store. That's right as long as the store has a place for every chat. If it holds less, set the number to what it holds, or questions go first whose text is gone. Whoever has waited 1,000 calls goes first.
* [`starts_stored`](../../../../library/engine/starts_stored) doesn't charge a call for what a returning chat had read before. It remembers such texts apart from the queue, so its number should fit the same store.
* `waits` stays at 1, since the queue is sorted before anything looks at it.
* [`calls_apart`](../../../../library/engine/calls_apart) with 1 gives prompts calls of their own, in turn with the calls of the replies under way. With 0 it does nothing.
* `starts_stored` has 50 for `least`: a text counts as a chat's home only if at least half of it is the chat's. At 0 an opening that all chats share would be enough, and places can then stand idle.
