# Text to tokens

`encode` turns a text into the tokens of the model's table, `Tables`. While it runs, every running reply stands still, so its time matters to all clients.

## Pieces are remembered within one text only

`encode` keeps the tokens of the pieces it has met, so that a word that comes back costs little. It forgets them when the text ends, on purpose. If they were kept for the next text, a client's request would be ready sooner when its words had been sent before, and the time of a reply would tell one client something about another's text.

To keep pieces longer, keep them apart for each client that may not learn of the others. The proofs won't stop you: they say that the tokens are right, and nothing about time.

## Numbers alone or in threes

The table gives each character a class, and [`boundary`](specs/Split.antt) says where the next piece ends. A character of class 2, a number, is a piece by itself. One of class 5 is taken together with up to two more of class 5 right after it, so 1234567 becomes 123, 456 and 7. Which of the two a model wants stands in its table alone. No table has a class 4: `span` takes that number to mean line breaks.

[`as_before`](specs/Alone.antt) proves that a piece that starts with any other class ends where it would without class 5, and [`Threes`](specs/Threes.antt) computes the pieces of some numbers, alone and in a sentence.
