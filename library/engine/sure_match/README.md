# Guesses only while something agrees

`sure_match longest window` is `last_match` that stops as soon as not even the last token occurs earlier in the window. One agreeing token is enough, so short chance matches still make guesses; there is no number for a least length. It searches again after each guessed token; a higher `longest` tells places apart by more tokens; a higher `window` looks further back and costs search.
