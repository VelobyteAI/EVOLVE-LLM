# Questions and texts by scores

`ranking places order worth budget share` takes the oldest question, then those with the lowest `order` whose tokens still fit `budget`. It fills empty sequences first, then gives up the text with the lowest `worth`. A small `budget` shortens calls but leaves long prompts waiting. A question sits out while another in the call computes the same first `share` tokens. `places` must be the engine's number of sequences.
