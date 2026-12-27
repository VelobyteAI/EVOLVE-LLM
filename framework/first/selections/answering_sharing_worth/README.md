# answering_sharing_worth

**[`answering_sharing_hearing`](../answering_sharing_hearing) for chats that come back to a full memory.** There the texts at rest are given back in the order of their sequences. Here a rule says how much each is worth, and the least worthy goes first ([`gives_by_worth`](../../../../library/engine/gives_by_worth)). The rule is `least_recent`: the text that has rested longest. The texts that waiting questions go on from are given back last, and of those the one of the last in the queue first.

**Only the questions that the next call can start count with their full length.** In the order of the queue, each uses up the tokens it still has to read of 512, as many as `shared_budget` lets into a call, and once nothing is left nobody else counts. The eldest reads a piece of its own and uses up nothing. The others in the queue count with the text they hold. If all of them counted in full, a long queue would fill the memory on paper, and the texts that it goes on from would be given back while memory is free.

`comes_home` stands inside `gives_by_worth`, so its two numbers stand there too.

[`rides_apart`](../../../../library/engine/rides_apart) stands around the thinker with 1, as on the other page. A reply that is still in one call can go into the next by naming the token to come. It gets one token there, and what the callable has ready for it stays unused in that call. So while a question that isn't under way goes, those under way stay out. They rest when their call is answered, and go into the next with their guesses.
