# Always a full guess from the own text

`last_match longest window` guesses the token that followed the longest, then newest, agreement with the end of the own text, and searches again for each further one. It always fills the count: if nothing agrees, it repeats the last token, where `sure_match` stops. So it guesses however weak the match is. A higher `longest` tells places apart by more tokens, a higher `window` looks further back; both cost search.
