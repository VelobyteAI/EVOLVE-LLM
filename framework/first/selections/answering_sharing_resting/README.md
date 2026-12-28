# answering_sharing_resting

**For more open chats than sequences, with a store in the callable.** A chat that rests gives its sequence to another. [`rests_chats`](../../../../library/engine/rests_chats) saves the end of its turn first, and the chat's next turn takes any free sequence and goes on from the store.

**The sequences are for the replies under way, the store is for those that rest.** So the callable should offer few sequences, and as many places as there may be chats at rest. The memory that `whole` names has to leave out what the places need.

* **512 is the longest reply that may come back in other words.** Many clients don't send a reply back as it was. The next prompt then leaves the saved text before the last reply, so the callable has to keep a state near the end of the last prompt along with the text. A text that would lose no more than 512 tokens isn't saved.
* It takes the first store that the callable offers. Without one it saves nothing.
* `most_wanted` decides what goes when the store is full: first what no waiting question starts with. If the store is too small for the chats at rest, most of them still find nothing.
* `write_back` saves the ends of turns only, no prompts.
* 1,024 texts are remembered to make the first piece of a returning chat long enough to reach what is stored.
* `waits` is 0 in `starts_within`: with 1, questions without a sequence aren't shown to the order. The order here is `first_come`; an adviser that sees stored texts goes around `ranking`.
* `rides_apart` stands at 0: with 1 it still holds running replies back for new questions that find no sequence.
