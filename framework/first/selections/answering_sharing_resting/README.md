# answering_sharing_resting

**[`answering_sharing_worth`](../answering_sharing_worth) for more open chats than sequences.** There a chat that rests keeps its text only as long as no other takes its sequence. Here the callable has a store, and [`turn_states`](../../../../library/engine/turn_states) saves the end of a turn there when its sequence is taken or given back. The chat's next turn takes any free sequence and goes on from the store.

**The sequences are for the replies under way, the store is for those that rest.** So the callable should offer few sequences and as many places as there may be open chats. The memory that `whole` names has to leave out what the places need.

* `turn_states` takes the first store that the callable offers. Without one it does nothing.
* `write_back` saves the ends of turns only. No prompt is saved, so no piece has to end early.
* The 512 stands twice, and both have to be the same: how far a saved text may go on behind the point where the next prompt leaves it. That point lies before the last reply if the client sends the reply back in other words. So 512 has to be more than the longest reply, and the callable has to keep a state near the end of the last prompt along with the text. Otherwise it computes the text anew.
* A text that loses no more than 512 tokens isn't saved.
* [`whole_loads`](../../../../library/engine/whole_loads) remembers the last 1,024 texts and makes the first piece of a chat that comes back long enough to reach what is stored.
