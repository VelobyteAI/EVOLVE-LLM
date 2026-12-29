# Guesses from what others have asked and been told

`kept_corpus rows width least longest stretch tries` copies what followed the longest match of `least` to `longest` tokens in the own text or others', also ended ones; the newest wins a tie. It guesses at most `stretch` tokens for each that agreed. It keeps the last `width` tokens of `rows` texts; with fewer rows than questions that guess at once they push each other out. More `tries` searches more places.

## What reply times may tell

Replies stay the model's own, whatever is guessed. But a guess that's right brings the next tokens sooner, and here guesses come from what others have asked and been told. **So somebody who watches the time can tell that others had the same words.** Take it only where everybody may know that of each other.

[`labelled`](../labelled) doesn't take it: it asks for proofs that a guess depends on the question's own text and on nobody else's question, and there are none here. An engine that doesn't keep clients apart takes it without a word.

## What to choose

* **`rows` times `width`** bounds the memory. That many places are taken at the start, each a token and a link, together with a table of fixed size. It never grows.
* **`tries`** bounds the search: it is how many places are looked at for one guess, the newest first.
* **`least`:** more means fewer guesses, since more tokens have to agree.
* **`longest`:** once that many tokens agree, it looks no further.

It holds no guess back. Put a wrapper round it that does, such as [`second_chance`](../second_chance).

## What it doesn't do

* It isn't told when a question ends. A row goes to the next new question in turn, the one given longest ago first.
* It expects a text only to grow. It notices another text under the same number only if that is shorter, or differs in the last token but one that it knew. Then the row begins again.
* That its guesses are any good isn't proved. What's proved is that the program does what its statement says.
