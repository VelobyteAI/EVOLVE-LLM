# Guesses from what others have asked and been told

`kept_corpus rows width least longest stretch tries` copies what followed the longest match of `least` to `longest` tokens in the own text or others', also ended ones; the newest wins a tie. It guesses at most `stretch` tokens for each that agreed. It keeps the last `width` tokens of `rows` texts; with fewer rows than questions that guess at once they push each other out. More `tries` searches more places.

## What reply times may tell

Replies stay the model's own, whatever is guessed. But a guess that's right makes a reply faster, and here guesses come from what others have asked and been told. **So somebody who watches the time can tell that others had the same words.** Take it only where everybody may know that of each other.

[`labelled`](../labelled) doesn't take it: it asks for proofs that a guess depends on the question's own text and on nobody else's question, and there are none here. An engine that doesn't keep clients apart takes it without a word.

## When it helps

What it sees of others can help when the questions are about similar work, for example edits in the same files. They needn't have the same prompt. Among questions about other kinds of work short matches hurt: they find places that agree by chance, and wrong guesses make calls longer. Long matches didn't hurt there. So far that comes from a model of the play.

The program itself has been played on recorded texts, in the rules that stand round the guesser of today's default, with more questions at once than in that model. The settings that gained most on edits lost on the other texts, and no setting tried there was quicker than today's guesser on the whole. **What it lacks is choosing, not speed:** its search costs next to nothing. It has not run on a card yet.

It holds no guess back. Put a wrapper round it that does, such as [`second_chance`](../second_chance).

## What to choose

Two things are bounded by numbers, whatever the texts are:

* **Memory, by `rows` times `width`.** That many places are taken at the start, each a token and a link, together with a table of fixed size. It never grows. `rows` has to be at least the number of questions that guess at once, otherwise they push each other out. `width` is how many of its last tokens a text keeps.
* **Time for the search, by `tries`:** how many places it looks at for one guess, the newest first.

The others say what counts as found:

* **`least`** is how many tokens have to agree. More means fewer guesses, and fewer wrong ones.
* **`longest`** is how far back it compares. The longest agreement wins, the newest on a tie.
* **`stretch`** is how many tokens it guesses at most for each that agreed.

## What it doesn't do

* It isn't told when a question ends. A row goes to the next new question in turn, the one given longest ago first.
* A text that changes under the same number begins its row again.
* That its guesses are any good isn't proved. What's proved is that the program does what its statement says.
