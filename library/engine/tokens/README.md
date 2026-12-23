# Text to tokens

`encode` turns a text into the tokens of the model's table, `Tables`. While it runs, every running reply stands still, so its time matters to all clients.

## Pieces are remembered within one text only

`encode` keeps the tokens of the pieces it has met, so that a word that comes back costs little. It forgets them when the text ends, on purpose. If they were kept for the next text, a client's request would be ready sooner when its words had been sent before, and the time of a reply would tell one client something about another's text.

To keep pieces longer, keep them apart for each client that may not learn of the others. The proofs won't stop you: they say that the tokens are right, and nothing about time.
