# An order that lets waiting count

`response_ratio` divides the tokens still to compute by one more than the calls the question has waited; the lowest goes first. A short question goes first, but a long one that has waited moves up. With at most one token to compute the number is 0, so a new question that is stored whole comes equal to a reply; `begun_first` around it puts the reply first. It is `shortest_prefill` with waiting counted.

A question with at most one token to compute always gets the lowest number. That is a reply being written, but also a new question whose text is already stored. [`begun_first`](../begun_first) around the order puts the reply first.

## For which engine

**For an engine in which a question that has begun keeps its sequence, such as [`running_ahead`](../running_ahead#who-keeps-a-sequence).** There it shortens the longest waits for a first token, of long prompts and mostly of short ones too. In return, a short question usually waits longer than with [`shortest_prefill`](../shortest_prefill), under which it often goes at once.

**Not for an engine without that rule, such as [`cut_guessing`](../cut_guessing), if long prompts come in pieces and there are more questions than sequences.** There a long prompt can lose its sequence between two pieces to another question whose turn has come. What was read of it is then read again, perhaps many times, and less gets done.

This was tried on a made-up model, not on a card.
