# Text to tokens

`encode` turns a text into the tokens of the model's table, `Tables`. While it runs, every running reply stands still, so its time matters to all clients.

## Pieces are remembered within one text only

`encode` keeps the tokens of the pieces it has met, so that a word that comes back costs little. It forgets them when the text ends, on purpose. If they were kept for the next text, a client's request would be ready sooner when its words had been sent before, and the time of a reply would tell one client something about another's text.

To keep pieces longer, keep them apart for each client that may not learn of the others. The proofs won't stop you: they say that the tokens are right, and nothing about time.

## Numbers alone or in threes

The table gives each character a class, and [`boundary`](specs/Split.antt) says where the next piece ends. A character of class 2, a number, is a piece by itself. One of class 5 is taken together with up to two more of class 5 right after it, so 1234567 becomes 123, 456 and 7. Which of the two a model wants stands in its table alone. No table has a class 4: `span` takes that number to mean line breaks.

[`as_before`](specs/Alone.antt) proves that a piece that starts with a lower class ends where it would without class 5, and [`Threes`](specs/Threes.antt) computes the pieces of some numbers, alone and in a sentence.

## Three rules in a row

Some tokenizers, DeepSeek's among them, cut a text three times: first at numbers, then at runs of Chinese and Japanese characters, then the rest by a rule in which a mark takes the Latin letters behind it, so `.name` stays whole. Their tables use only the classes from 6 on, and [`apart`](specs/Split.antt) says where a piece ends:

| Class | Characters |
| --- | --- |
| 6 | letters, and marks that belong to a letter |
| 7 | punctuation and symbols |
| 8 | white space |
| 9 | numbers, up to three together |
| 10, 11 | what would be 6 or 7, but in one of the ranges `一-龥`, `぀-ゟ` and `゠-ヿ` |
| 12 | everything else |

White space before a class from 9 to 11 is cut as at the end of a text, since the earlier rules have ended the text there. A table with lower classes is read as before: [`as_before` and `threes_as_before`](specs/Alone.antt) say so for every class it can have. [`Marks_first`](specs/Marks_first.antt) computes some pieces.
