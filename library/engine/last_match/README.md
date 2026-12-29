# Always a full guess from the own text

`last_match longest window` guesses the token that followed the longest, then newest, agreement with the end of the own text, and searches again for each further one. It always fills the count: if nothing agrees, it repeats the last token, where `sure_match` stops. A higher `window` looks further back. Not for `running_ahead` or `rests_in_order`: a reply with a guess sits out the next call there, so all would.
