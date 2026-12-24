# Who guesses, and how much

A guess is a few tokens that a question sends along with its next call. The model checks them all at once, and the right ones save calls. This package says what the two rules look like that an engine such as [`guessing`](../guessing) or [`running_ahead`](../running_ahead) asks for guesses:

* **A `Count`** says for each question how many tokens may be guessed for it.
* **A `Guesser`** gets those numbers with the texts and says the guesses.

Neither can make a reply wrong, whatever it says, because every guess is checked. So neither has anything to prove.

## What the time of a reply can tell

Some guessers also look through the texts of other questions, `corpus_lookup` and `ring_corpus` for example. The reply stays the model's own, but it comes faster if somebody else had the same words. **So a client who watches the time can learn what another client sent or was told.** Where clients must not learn that, take a guesser that is proved to look only at its own question: [`own_guesses`](../own_guesses/package.evolve) has the two statements, `Own_text` and `Own_question`.

## What a count doesn't know

* **It is asked before the guesser.** It learns how many questions may guess, not which of them will have a guess. Tokens it sets aside for a question without one are lost to the others.
* **Its list is not the next call.** It also holds the questions that still wait for a sequence. For them `fresh` counts the prompt that is still to be read, and `running` is the length of the whole list. So neither the sum of `fresh` nor `running` tells how large the next call will be.

A rule for a whole call, for example how many guessed tokens it may hold, therefore belongs around the guesser. There the guesses are known. [`earning`](../earning) is made that way: it lets all guesses of a call go out, or none.

## What a guesser must not do

**Copy or read only what you look at. The text can be very long.** A guesser is asked at every step for every running reply, with its whole text. One that looks at the last few thousand tokens and copies all of them first gets slower as replies grow, and every engine that uses it does, too. The proof doesn't notice. [`last_match`](../last_match) and [`sure_match`](../sure_match) copy only their window.
