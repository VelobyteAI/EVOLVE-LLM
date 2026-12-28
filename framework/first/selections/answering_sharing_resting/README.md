# answering_sharing_resting

**For more open chats than sequences, with a store in the callable.** A chat that rests gives its sequence to another. [`rests_chats`](../../../../library/engine/rests_chats) saves the end of its turn first, and the chat's next turn takes any free sequence and goes on from the store.

**The sequences are for the replies under way, the store is for those that rest.** So the callable should offer few sequences, and as many places as there may be chats at rest. The memory that `whole` names has to leave out what the places need.

* **512 is the longest reply that may come back in other words.** Many clients don't send a reply back as it was. The next prompt then leaves the saved text before the last reply, so the callable has to keep a state near the end of the last prompt along with the text. A text that would lose no more than 512 tokens isn't saved.
* It takes the first store that the callable offers. Without one it saves nothing.
* `most_wanted` decides what goes when the store is full: first what no waiting question starts with. If the store is too small for the chats at rest, most of them still find nothing.
* `write_back` saves the ends of turns only, no prompts.
* 1,024 texts are remembered to make the first piece of a returning chat long enough to reach what is stored.
* [`rests_in_order`](../../../../library/engine/rests_in_order) ties the queue to the store. [`serves_stored`](../../../../library/engine/serves_stored) remembers as many texts as the store has places, for the order of the queue and for what a call is charged. A chat's new text takes the place of its old one by the same 512 as in the store. So nobody sets a number for it, and with fewer places than chats the queue doesn't count on texts that are gone. When the store is full, it drops first what no waiting question starts with, and the queue forgets what left longest ago. So now and then the two differ.
* [`waits_in_order`](../../../../library/engine/waits_in_order) decides who goes first, and [`warm_first`](../../../../library/engine/warm_first) is its order: those who have at least half of their question kept, then the others, both by arrival. If all chats share a long opening, set the 50 above the part that it makes up of a new chat's question. The two zeros behind 16384 are for those who wait long. With a 4 as the first, only the oldest new question may go after every fourth time that somebody new is let in. The second is a limit in calls: while someone has waited that long, nobody goes who hasn't. Set it above the usual wait. With both at 0, a chat whose text is gone waits behind all whose text is there.
* [`starts_stored`](../../../../library/engine/starts_stored) doesn't charge a call for what a returning chat had read before, up to 16384 tokens a call.
* `rides_apart` stands at 1: while a question that isn't under way goes, the replies under way stay out, and go into the next call with their guesses.
