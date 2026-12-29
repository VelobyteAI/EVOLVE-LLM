# An order that lets waiting count

`response_ratio` divides the tokens still to compute by one more than the calls the question has waited; the lowest goes first. A short question goes first, but a long one that has waited moves up. With at most one token to compute the number is 0, so a new question that is stored whole comes equal to a reply; `begun_first` around it puts the reply first. It is `shortest_prefill` with waiting counted.

**It fits an engine in which a question that has begun keeps its place,** such as [`running_ahead`](../running_ahead#who-keeps-a-sequence) or [`rests_in_order`](../rests_in_order). In one without that rule, such as [`cut_guessing`](../cut_guessing#a-half-read-prompt-can-lose-its-sequence), a long prompt can lose its sequence between two pieces to another question that has waited longer. What was read of it is then read again, perhaps many times.
