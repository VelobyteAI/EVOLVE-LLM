# Strong matches guess all they may

`slot_conf_corpus mo sl st sb nw nb md win` guesses the full count from `sl` agreeing tokens on, else `st` for each. Sequences, other questions and `md` kept texts must beat an own match by over `sb`. Own places within `nw` tokens count `nb` longer, but more than `sb` adds nothing, as the own sequence is searched too.

## Its numbers

`slot_conf_corpus.mo` is how many tokens at the end of the question's text have to agree with a place before the tokens behind that place are guessed. A lower value guesses more often, and is wrong more often.

`slot_conf_corpus.win` is how many tokens at the end of each text are searched, and how many of a kept text are kept. A higher value finds more and makes each guess take longer.
