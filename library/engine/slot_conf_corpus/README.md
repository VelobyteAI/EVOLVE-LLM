# Strong matches guess all they may

`slot_conf_corpus min_order strong_len stretch self_bias near_win near_bonus max_docs window` guesses the full count from `strong_len` agreeing tokens on, else `stretch` for each. Sequences, other questions and `max_docs` kept texts must beat an own match by over `self_bias`. Own places within `near_win` tokens count `near_bonus` longer, but more than `self_bias` adds nothing, as the own sequence is searched too.
