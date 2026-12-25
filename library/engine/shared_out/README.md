# Sharing out the room of a call

`shared_out room more` is the last [pass](../passes) of a row. The passes before it say what they would like, and this one makes a call of it that fits.

* **`room`** is how many tokens of the texts a call reads in all. It reads more only if the floors alone ask for more. A small number keeps the pauses in running replies short, a large one finishes long prompts sooner.
* **`more`** is how many tokens the call may check or draw besides, over all lines together.

It goes through the lines in their order. Each gets the sequence that a floor keeps for it, or the one it named, or any that is open, and as much room as is left. So a question with one line before has one line in the call ([`shared_once`](specs/Once.antt)). A line that no longer gets its whole text gets part of it, and then no guess. A line that finds no sequence or no room isn't in the call.

[`Message`](specs/Message.antt) bounds the message by the number of sequences, `room` and `more`, and [`Settled`](specs/Settled.antt) says that no sequence is given twice and that what the floors ask for stays.

Put nothing after it: a later pass can ask for more than there is room for.
